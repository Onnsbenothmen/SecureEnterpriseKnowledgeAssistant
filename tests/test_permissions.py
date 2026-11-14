"""Tests for RBAC policy resolution and Chroma filter construction."""

from __future__ import annotations

import pytest

from src.ingestion.load import load_documents
from src.permissions.rbac import (
    UserNotFoundError,
    build_chroma_filter,
    can_access_document,
    get_user,
    get_user_permissions,
    resolve_status_filter,
)


@pytest.fixture()
def docs_by_id(tmp_settings):
    return {document.doc_id: document.metadata for document in load_documents(tmp_settings.raw_docs_dir)}


def test_all_users_resolve_with_permissions(tmp_settings) -> None:
    expected = {
        "u001": ("employe", "internal"),
        "u002": ("employe", "internal"),
        "u003": ("manager", "confidential"),
        "u004": ("rh", "restricted"),
        "u005": ("finance", "restricted"),
        "u006": ("it", "restricted"),
        "u007": ("admin", "restricted"),
        "u008": ("employe", "internal"),
        "u009": ("manager", "confidential"),
        "u010": ("manager", "confidential"),
    }
    for user_id, (role, max_confidentiality) in expected.items():
        user = get_user(user_id, tmp_settings)
        assert user.role == role
        assert user.max_confidentiality == max_confidentiality
        assert user.allowed_departments
        permissions = get_user_permissions(user_id, tmp_settings)
        assert permissions["user_id"] == user_id
        assert permissions["role"] == role


def test_unknown_user_raises(tmp_settings) -> None:
    with pytest.raises(UserNotFoundError):
        get_user("u999", tmp_settings)


def test_employee_cannot_see_salary_grid(tmp_settings, docs_by_id) -> None:
    employee = get_user("u001", tmp_settings)
    assert can_access_document(employee, docs_by_id["hr-conges-payes"]) is True
    assert can_access_document(employee, docs_by_id["hr-grille-salaires"]) is False
    assert can_access_document(employee, docs_by_id["fin-budget-2026"]) is False


def test_rh_can_see_salary_grid(tmp_settings, docs_by_id) -> None:
    rh = get_user("u004", tmp_settings)
    assert can_access_document(rh, docs_by_id["hr-grille-salaires"]) is True
    assert can_access_document(rh, docs_by_id["fin-budget-2026"]) is False


def test_manager_confidential_but_not_restricted(tmp_settings, docs_by_id) -> None:
    manager = get_user("u009", tmp_settings)
    assert can_access_document(manager, docs_by_id["hr-discipline"]) is True
    assert can_access_document(manager, docs_by_id["fin-paie"]) is True
    assert can_access_document(manager, docs_by_id["hr-grille-salaires"]) is False
    assert can_access_document(manager, docs_by_id["fin-budget-2026"]) is False


def test_isolation_between_sensitive_departments(tmp_settings, docs_by_id) -> None:
    finance = get_user("u005", tmp_settings)
    it_user = get_user("u006", tmp_settings)
    assert can_access_document(finance, docs_by_id["fin-budget-it"]) is True
    assert can_access_document(finance, docs_by_id["it-architecture-reseau"]) is False
    assert can_access_document(it_user, docs_by_id["it-architecture-reseau"]) is True
    assert can_access_document(it_user, docs_by_id["fin-budget-it"]) is False


def test_admin_bypasses_department_and_confidentiality(tmp_settings, docs_by_id) -> None:
    admin = get_user("u007", tmp_settings)
    for doc_id, metadata in docs_by_id.items():
        assert can_access_document(admin, metadata) is True, doc_id


def test_chroma_filter_contains_acl_and_status(tmp_settings) -> None:
    employee = get_user("u001", tmp_settings)
    where = build_chroma_filter(employee)
    assert where["$and"][0] == {"status": "current"}
    rendered = repr(where)
    assert "acl_employe" in rendered
    assert "department" in rendered
    assert "confidentiality" in rendered
    assert "acl_rh" not in rendered


def test_chroma_filter_admin_still_has_acl(tmp_settings) -> None:
    admin = get_user("u007", tmp_settings)
    where = build_chroma_filter(admin)
    rendered = repr(where)
    assert "acl_admin" in rendered
    assert "department" not in rendered


def test_chroma_filter_supports_version_and_doc_ids(tmp_settings) -> None:
    rh = get_user("u004", tmp_settings)
    where = build_chroma_filter(rh, status="all", doc_ids=["hr-grille-salaires"], version="1.0")
    rendered = repr(where)
    assert "hr-grille-salaires" in rendered
    assert "1.0" in rendered
    assert "status" not in rendered


def test_status_resolution(tmp_settings) -> None:
    assert resolve_status_filter(None, None, tmp_settings) == "current"
    assert resolve_status_filter(None, "1.0", tmp_settings) == "all"
    assert resolve_status_filter("superseded", None, tmp_settings) == "superseded"
    with pytest.raises(ValueError):
        resolve_status_filter("bogus", None, tmp_settings)
