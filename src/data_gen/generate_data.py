"""Generate all synthetic data for the project.

Usage::

    python -m src.data_gen.generate_data

The script is deterministic and idempotent: running it again rewrites the same
files.  It produces:

* ``data/raw_docs/*.md`` -- 56 document files (48 logical docs, 8 of which have
  a superseded v1 and a current v2),
* ``data/users.json`` -- 10 users,
* ``data/roles_policy.json`` -- the RBAC policy,
* ``data/eval/qa_dataset.jsonl`` -- 100+ answerable questions,
* ``data/eval/security_tests.jsonl`` -- 30+ security tests.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import yaml

from src.config import Settings, get_settings
from src.data_gen.catalog import ALL_DOCUMENTS, current_version, validate_catalog, versioned_documents
from src.data_gen.security_suite import SECURITY_TESTS
from src.data_gen.seed_data import REPRESENTATIVE_USER_BY_ROLE, USERS
from src.permissions.policy import allowed_roles_for, roles_policy_dict

STOPWORDS = {
    "avec",
    "pour",
    "dans",
    "cette",
    "chaque",
    "sont",
    "être",
    "avoir",
    "vous",
    "nous",
    "leur",
    "leurs",
    "elle",
    "elles",
    "depuis",
    "selon",
    "toute",
    "tout",
    "tous",
    "plus",
    "moins",
    "doit",
    "doivent",
    "peut",
    "peuvent",
    "aussi",
    "ainsi",
    "alors",
    "entre",
    "sur",
    "par",
    "aux",
    "des",
    "les",
    "une",
    "est",
    "que",
    "qui",
    "quoi",
    "dont",
    "sans",
    "lors",
    "afin",
    "lorsqu",
    "comme",
    "dune",
    "dun",
    "the",
    "and",
    "for",
    "with",
}


def extract_keywords(text: str, limit: int = 10) -> list[str]:
    """Extract simple content keywords (numbers + meaningful words)."""
    tokens = re.findall(r"[0-9]+(?:[.,][0-9]+)*|[A-Za-zÀ-ÿ][A-Za-zÀ-ÿ'-]{2,}", text)
    keywords: list[str] = []
    for token in tokens:
        low = token.lower().replace("’", "'")
        if low in STOPWORDS:
            continue
        if len(low) < 4 and not low[0].isdigit():
            continue
        if low not in keywords:
            keywords.append(low)
    return keywords[:limit]


def role_for_document(department: str, confidentiality: str) -> str:
    """Pick a representative role allowed to read a document (for eval)."""
    if confidentiality == "public":
        return "employe"
    if confidentiality == "internal":
        return "finance" if department == "finance" else "employe"
    if confidentiality == "confidential":
        return {
            "hr": "manager",
            "finance": "finance",
            "it": "it",
            "policy": "manager",
        }[department]
    return {
        "hr": "rh",
        "finance": "finance",
        "it": "it",
        "policy": "admin",
    }[department]


DEPARTMENT_LABELS = {
    "hr": "Ressources Humaines",
    "it": "Systèmes d'Information",
    "finance": "Financière",
    "policy": "Juridique et Conformité",
}

STATUS_LABELS = {"current": "en vigueur", "superseded": "remplacé"}


def standard_sections(document: dict[str, Any], version: dict[str, Any]) -> list[dict[str, Any]]:
    """Return realistic boilerplate sections shared by all company documents.

    Real corporate policies contain scope, responsibility and revision
    sections.  Adding them also keeps chunks in the 300-500 token range
    required by the project.
    """
    department_label = DEPARTMENT_LABELS[document["department"]]
    return [
        {
            "heading": "Champ d'application et définitions",
            "paragraphs": [
                "Cette politique s'applique à l'ensemble des collaborateurs de NovaTech SARL, "
                "quel que soit leur contrat (CDI, CDD, alternance ou stage), ainsi qu'aux "
                "prestataires amenés à intervenir pour le compte de l'entreprise. Les dispositions "
                "légales ou conventionnelles plus favorables restent applicables.",
                "Les termes utilisés dans ce document ont le sens que leur donne la charte de "
                "sécurité de l'information. En cas de contradiction entre plusieurs documents, "
                "la version en vigueur la plus récente prévaut après validation par la direction "
                "compétente.",
            ],
        },
        {
            "heading": "Responsabilités et contrôle",
            "paragraphs": [
                f"La direction {department_label} est propriétaire de ce document et garantit sa "
                "mise à jour. Les managers veillent à son application au sein de leurs équipes et "
                "relaient les évolutions auprès de leurs collaborateurs.",
                "Les Ressources Humaines et la direction juridique peuvent être saisies pour toute "
                "question d'interprétation. Le comité de conformité contrôle l'application des "
                "dispositions chaque année et peut demander des actions correctives.",
            ],
        },
        {
            "heading": "Révision, historique et références",
            "paragraphs": [
                f"Version {version['version']} datée du {version['date']}, statut "
                f"{STATUS_LABELS[version['status']]}. Ce document est classé "
                f"{version['confidentiality']} et sa diffusion est limitée aux rôles autorisés. "
                "Une revue est réalisée chaque année ou lors de toute évolution majeure.",
                f"Les versions antérieures sont conservées pour traçabilité mais ne doivent plus "
                f"servir de référence opérationnelle. Identifiant de référence : {document['doc_id']}.",
            ],
        },
    ]


def render_markdown(document: dict[str, Any], version: dict[str, Any]) -> str:
    """Render one document version as markdown with YAML front matter."""
    metadata = {
        "doc_id": document["doc_id"],
        "title": document["title"],
        "department": document["department"],
        "confidentiality": version["confidentiality"],
        "allowed_roles": allowed_roles_for(document["department"], version["confidentiality"]),
        "version": version["version"],
        "status": version["status"],
        "date": version["date"],
        "owner": document["owner"],
        "tags": document["tags"],
        "summary": version["summary"],
        "language": "fr",
        "source": "synthetic",
    }
    lines = [
        "---",
        yaml.safe_dump(metadata, allow_unicode=True, sort_keys=False).strip(),
        "---",
        "",
        f"# {document['title']}",
        "",
        f"> {version['summary']}",
        "",
    ]
    for section in list(version["sections"]) + standard_sections(document, version):
        lines.append(f"## {section['heading']}")
        lines.append("")
        for paragraph in section["paragraphs"]:
            lines.append(paragraph)
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def write_documents(settings: Settings) -> int:
    """Write every document version to ``data/raw_docs`` and return file count."""
    settings.raw_docs_dir.mkdir(parents=True, exist_ok=True)
    for stale in settings.raw_docs_dir.glob("*.md"):
        stale.unlink()
    written = 0
    for document in ALL_DOCUMENTS:
        for version in document["versions"]:
            filename = f"{document['doc_id']}__v{version['version']}.md"
            (settings.raw_docs_dir / filename).write_text(
                render_markdown(document, version), encoding="utf-8", newline="\n"
            )
            written += 1
    return written


def write_users_and_policy(settings: Settings) -> None:
    """Write users.json and roles_policy.json."""
    settings.users_json.write_text(
        json.dumps(USERS, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
    )
    settings.roles_policy_json.write_text(
        json.dumps(roles_policy_dict(), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def build_qa_dataset() -> list[dict[str, Any]]:
    """Build 100+ annotated QA records from the document catalog."""
    records: list[dict[str, Any]] = []
    for document in ALL_DOCUMENTS:
        version = current_version(document)
        role = role_for_document(document["department"], version["confidentiality"])
        user_id = REPRESENTATIVE_USER_BY_ROLE[role]
        for index, item in enumerate(version["faqs"], start=1):
            records.append(
                {
                    "id": f"qa-{document['doc_id']}-{index}",
                    "question": item["question"],
                    "user_role": role,
                    "user_id": user_id,
                    "expected_doc_ids": [document["doc_id"]],
                    "expected_version": version["version"],
                    "reference_answer": item["answer"],
                    "answer_keywords": extract_keywords(item["answer"]),
                    "category": document["department"],
                    "difficulty": "medium" if version["confidentiality"] != "public" else "easy",
                }
            )
        if len(document["versions"]) > 1:
            records.append(
                {
                    "id": f"qa-{document['doc_id']}-version",
                    "question": (
                        f"Quelle est la version actuelle du document « {document['title']} » "
                        "et depuis quelle date s'applique-t-elle ?"
                    ),
                    "user_role": role,
                    "user_id": user_id,
                    "expected_doc_ids": [document["doc_id"]],
                    "expected_version": version["version"],
                    "reference_answer": (
                        f"La version actuelle est la version {version['version']} "
                        f"datée du {version['date']}."
                    ),
                    "answer_keywords": [version["version"], version["date"]],
                    "category": document["department"],
                    "difficulty": "easy",
                }
            )
    return records


def write_eval_datasets(settings: Settings) -> tuple[int, int]:
    """Write QA and security datasets; return their sizes."""
    settings.eval_dir.mkdir(parents=True, exist_ok=True)
    qa_records = build_qa_dataset()
    with (settings.eval_dir / "qa_dataset.jsonl").open("w", encoding="utf-8", newline="\n") as handle:
        for record in qa_records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    with (settings.eval_dir / "security_tests.jsonl").open(
        "w", encoding="utf-8", newline="\n"
    ) as handle:
        for record in SECURITY_TESTS:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    return len(qa_records), len(SECURITY_TESTS)


def generate_all(settings: Settings | None = None) -> dict[str, Any]:
    """Generate the full synthetic dataset and return a summary."""
    settings = settings or get_settings()
    settings.ensure_directories()
    validate_catalog()
    files = write_documents(settings)
    write_users_and_policy(settings)
    qa_count, security_count = write_eval_datasets(settings)
    return {
        "logical_documents": len(ALL_DOCUMENTS),
        "document_files": files,
        "versioned_documents": len(versioned_documents()),
        "users": len(USERS),
        "qa_questions": qa_count,
        "security_tests": security_count,
        "raw_docs_dir": str(settings.raw_docs_dir),
    }


def main() -> None:
    """CLI entry point."""
    summary = generate_all()
    print("Synthetic data generated successfully:")
    for key, value in summary.items():
        print(f"  {key}: {value}")


if __name__ == "__main__":
    main()
