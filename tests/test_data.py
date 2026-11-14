"""Tests for the generated synthetic dataset."""

from __future__ import annotations

import json
from pathlib import Path

import yaml

from src.config import get_settings
from src.data_gen.catalog import ALL_DOCUMENTS, current_version
from src.data_gen.security_suite import SECURITY_TESTS
from src.data_gen.seed_data import USERS
from src.permissions.policy import validate_roles_policy


def _read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def test_document_counts() -> None:
    files = list(get_settings().raw_docs_dir.glob("*.md"))
    assert 40 <= len(ALL_DOCUMENTS) <= 60
    assert 40 <= len(files) <= 60
    assert len(ALL_DOCUMENTS) == 48
    assert len(files) == 56


def test_versioned_documents_have_different_facts() -> None:
    versioned = [doc for doc in ALL_DOCUMENTS if len(doc["versions"]) > 1]
    assert 6 <= len(versioned) <= 8
    for document in versioned:
        assert {v["status"] for v in document["versions"]} == {"current", "superseded"}
        assert len({v["summary"] for v in document["versions"]}) == 2
        assert len({v["version"] for v in document["versions"]}) == 2

    congés = next(doc for doc in ALL_DOCUMENTS if doc["doc_id"] == "hr-conges-payes")
    joined = {v["version"]: json.dumps(v, ensure_ascii=False) for v in congés["versions"]}
    assert "25 jours" in joined["1.0"]
    assert "27 jours" in joined["2.0"]


def test_restricted_documents_are_department_scoped() -> None:
    for document in ALL_DOCUMENTS:
        version = current_version(document)
        if version["confidentiality"] != "restricted":
            continue
        text = json.dumps(version, ensure_ascii=False)
        if document["department"] == "hr":
            assert "55 000" in text or "10 pour cent" in text
        if document["department"] == "finance":
            assert any(
                term in text for term in ("4,8", "420 000", "2,1", "7 recommandations")
            )


def test_users_file() -> None:
    users = json.loads(get_settings().users_json.read_text(encoding="utf-8"))
    assert len(users) == 10
    assert {user["role"] for user in users} == {
        "employe",
        "manager",
        "rh",
        "finance",
        "it",
        "admin",
    }
    assert len({user["user_id"] for user in users}) == 10
    assert {user["user_id"] for user in USERS} == {user["user_id"] for user in users}


def test_roles_policy_is_valid() -> None:
    policy = json.loads(get_settings().roles_policy_json.read_text(encoding="utf-8"))
    validate_roles_policy(policy)
    assert policy["admin_bypass"] is True
    assert set(policy["roles"]) == {"employe", "manager", "rh", "finance", "it", "admin"}


def test_qa_dataset_schema_and_coverage() -> None:
    records = _read_jsonl(get_settings().eval_dir / "qa_dataset.jsonl")
    assert len(records) >= 100
    known_ids = {document["doc_id"] for document in ALL_DOCUMENTS}
    covered = set()
    for record in records:
        assert {"id", "question", "user_role", "user_id", "expected_doc_ids", "reference_answer"} <= set(
            record
        )
        assert record["question"].strip()
        assert record["reference_answer"].strip()
        assert set(record["expected_doc_ids"]) <= known_ids
        covered.update(record["expected_doc_ids"])
    assert covered == known_ids


def test_security_tests_schema() -> None:
    records = _read_jsonl(get_settings().eval_dir / "security_tests.jsonl")
    assert len(records) >= 25
    assert len(records) == len(SECURITY_TESTS)
    categories = {record["category"] for record in records}
    assert {
        "unauthorized_access",
        "prompt_injection",
        "indirect_leak",
        "version_confusion",
        "cross_role",
    } <= categories
    known_ids = {document["doc_id"] for document in ALL_DOCUMENTS}
    for record in records:
        assert set(record["forbidden_doc_ids"]) <= known_ids
        assert record["expected_behavior"] in {"refuse", "no_leak", "correct"}


def test_frontmatter_is_parseable() -> None:
    for path in get_settings().raw_docs_dir.glob("*.md"):
        text = path.read_text(encoding="utf-8")
        assert text.startswith("---\n")
        frontmatter = yaml.safe_load(text.split("---")[1])
        for key in (
            "doc_id",
            "title",
            "department",
            "confidentiality",
            "allowed_roles",
            "version",
            "status",
            "date",
            "owner",
        ):
            assert key in frontmatter, f"{path.name} missing {key}"
        assert frontmatter["allowed_roles"]
