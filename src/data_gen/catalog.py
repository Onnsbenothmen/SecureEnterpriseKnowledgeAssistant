"""Aggregate document catalog and validation helpers."""

from __future__ import annotations

from typing import Any

from src.data_gen.catalog_finance import FINANCE_DOCUMENTS
from src.data_gen.catalog_hr import HR_DOCUMENTS
from src.data_gen.catalog_it import IT_DOCUMENTS
from src.data_gen.catalog_policy import POLICY_DOCUMENTS

ALL_DOCUMENTS: list[dict[str, Any]] = (
    HR_DOCUMENTS + IT_DOCUMENTS + FINANCE_DOCUMENTS + POLICY_DOCUMENTS
)

DEPARTMENT_LABELS: dict[str, str] = {
    "hr": "Ressources Humaines",
    "it": "Informatique",
    "finance": "Finance",
    "policy": "Politiques d'entreprise",
}


def iter_versions(document: dict[str, Any]):
    """Yield ``(document, version)`` tuples for every version of a document."""
    for version in document["versions"]:
        yield document, version


def current_version(document: dict[str, Any]) -> dict[str, Any]:
    """Return the current version of a logical document."""
    for version in document["versions"]:
        if version["status"] == "current":
            return version
    raise ValueError(f"Document {document['doc_id']!r} has no current version")


def validate_catalog(documents: list[dict[str, Any]] | None = None) -> None:
    """Validate document IDs, versions and confidentiality values."""
    docs = documents or ALL_DOCUMENTS
    seen_logical: set[str] = set()
    file_count = 0
    for document in docs:
        doc_id = document["doc_id"]
        if doc_id in seen_logical:
            raise ValueError(f"Duplicate doc_id: {doc_id}")
        seen_logical.add(doc_id)
        if len(document["versions"]) > 1:
            statuses = sorted(v["status"] for v in document["versions"])
            if statuses.count("current") != 1:
                raise ValueError(f"{doc_id}: expected exactly one current version, got {statuses}")
        for version in document["versions"]:
            file_count += 1
            if version["confidentiality"] not in {
                "public",
                "internal",
                "confidential",
                "restricted",
            }:
                raise ValueError(f"{doc_id}: bad confidentiality {version['confidentiality']}")
            if not version["sections"]:
                raise ValueError(f"{doc_id} v{version['version']}: no sections")
    if not 40 <= len(docs) <= 60:
        raise ValueError(f"Expected 40-60 logical documents, got {len(docs)}")
    versioned = [d for d in docs if len(d["versions"]) > 1]
    if not 6 <= len(versioned) <= 8:
        raise ValueError(f"Expected 6-8 versioned documents, got {len(versioned)}")
    if not 40 <= file_count <= 60:
        raise ValueError(f"Expected 40-60 document files, got {file_count}")


def versioned_documents() -> list[dict[str, Any]]:
    """Return the logical documents that have several versions."""
    return [document for document in ALL_DOCUMENTS if len(document["versions"]) > 1]
