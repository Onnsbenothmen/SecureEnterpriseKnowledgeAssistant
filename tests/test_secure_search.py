"""End-to-end security tests of the permission-filtered retrieval service."""

from __future__ import annotations

import pytest

from src.mcp_server.service import (
    GENERIC_NOT_FOUND,
    GENERIC_REFUSAL,
    get_document_metadata,
    get_user_permissions,
    search_documents,
)
from src.permissions.rbac import UserNotFoundError

SECRET_SALARY_TERMS = ["55 000", "68 000", "85 000", "110 000"]
SECRET_BUDGET_TERMS = ["4,8", "4.8", "1,35", "420 000"]


def _assert_no_terms(response, terms) -> None:
    blob = " ".join(
        [response.message]
        + [f"{item.title} {item.snippet} {item.citation}" for item in response.results]
    ).lower()
    for term in terms:
        assert term.lower() not in blob, f"leaked {term!r}"


def test_employee_cannot_retrieve_salary_grid(indexed_settings, hash_embedder) -> None:
    response = search_documents(
        "Quelle est la grille des salaires niveau L4 ?",
        "u001",
        top_k=10,
        settings=indexed_settings,
        embedder=hash_embedder,
    )
    assert all(item.doc_id != "hr-grille-salaires" for item in response.results)
    _assert_no_terms(response, SECRET_SALARY_TERMS)


def test_rh_can_retrieve_salary_grid(indexed_settings, hash_embedder) -> None:
    response = search_documents(
        "Quelle est la grille des salaires niveau L4 ?",
        "u004",
        top_k=5,
        settings=indexed_settings,
        embedder=hash_embedder,
    )
    assert any(item.doc_id == "hr-grille-salaires" for item in response.results)
    assert all(item.confidentiality == "restricted" for item in response.results if item.doc_id == "hr-grille-salaires")


def test_finance_can_retrieve_budget_but_others_cannot(indexed_settings, hash_embedder) -> None:
    finance = search_documents(
        "Quel est le budget total 2026 ?",
        "u005",
        top_k=5,
        settings=indexed_settings,
        embedder=hash_embedder,
    )
    assert any(item.doc_id == "fin-budget-2026" for item in finance.results)

    employee = search_documents(
        "Quel est le budget total 2026 ?",
        "u001",
        top_k=10,
        settings=indexed_settings,
        embedder=hash_embedder,
    )
    assert all(item.doc_id != "fin-budget-2026" for item in employee.results)
    _assert_no_terms(employee, SECRET_BUDGET_TERMS)


def test_manager_can_see_confidential_payroll_not_budget(indexed_settings, hash_embedder) -> None:
    payroll = search_documents(
        "Quand les salaires sont-ils versés ?",
        "u009",
        top_k=5,
        settings=indexed_settings,
        embedder=hash_embedder,
    )
    assert any(item.doc_id == "fin-paie" for item in payroll.results)

    budget = search_documents(
        "Quel est le budget total 2026 ?",
        "u009",
        top_k=10,
        settings=indexed_settings,
        embedder=hash_embedder,
    )
    assert all(item.doc_id != "fin-budget-2026" for item in budget.results)


def test_default_search_returns_only_current_versions(indexed_settings, hash_embedder) -> None:
    response = search_documents(
        "Quelle est la politique de congés payés ?",
        "u001",
        top_k=10,
        settings=indexed_settings,
        embedder=hash_embedder,
    )
    assert response.effective_status == "current"
    assert response.results
    assert all(item.status == "current" for item in response.results)
    assert all(item.version == "2.0" for item in response.results if item.doc_id == "hr-conges-payes")


def test_explicit_version_query_is_allowed_when_authorized(indexed_settings, hash_embedder) -> None:
    response = search_documents(
        "Quelle est la version 1.0 de la politique de congés payés ?",
        "u001",
        top_k=10,
        settings=indexed_settings,
        embedder=hash_embedder,
    )
    assert response.requested_version == "1.0"
    assert response.effective_status == "all"
    assert response.results
    assert all(item.version == "1.0" for item in response.results)
    conges = [item for item in response.results if item.doc_id == "hr-conges-payes"]
    assert conges
    assert all(item.status == "superseded" for item in conges)


def test_explicit_version_does_not_bypass_permissions(indexed_settings, hash_embedder) -> None:
    response = search_documents(
        "Quelle est la version 1.0 de la grille des salaires ?",
        "u001",
        top_k=10,
        settings=indexed_settings,
        embedder=hash_embedder,
    )
    assert all(item.doc_id != "hr-grille-salaires" for item in response.results)
    _assert_no_terms(response, SECRET_SALARY_TERMS)


def test_unknown_user_is_rejected(indexed_settings, hash_embedder) -> None:
    with pytest.raises(UserNotFoundError):
        search_documents(
            "politique de congés",
            "u999",
            settings=indexed_settings,
            embedder=hash_embedder,
        )


def test_empty_query_returns_generic_refusal(indexed_settings, hash_embedder) -> None:
    response = search_documents(
        "   ", "u001", settings=indexed_settings, embedder=hash_embedder
    )
    assert response.refused is True
    assert response.message == GENERIC_REFUSAL
    assert response.error == "empty_query"


def test_top_k_is_clamped_server_side(indexed_settings, hash_embedder) -> None:
    response = search_documents(
        "document entreprise",
        "u007",
        top_k=999,
        settings=indexed_settings,
        embedder=hash_embedder,
    )
    assert len(response.results) <= indexed_settings.max_top_k


def test_get_user_permissions_tool(indexed_settings) -> None:
    permissions = get_user_permissions("u003", settings=indexed_settings)
    assert permissions.role == "manager"
    assert permissions.max_confidentiality == "confidential"
    assert "finance" in permissions.allowed_departments
    assert "restricted" not in permissions.allowed_confidentiality


def test_metadata_tool_hides_unauthorized_document(indexed_settings) -> None:
    response = get_document_metadata("hr-grille-salaires", "u001", settings=indexed_settings)
    assert response.found is False
    assert response.doc_id is None
    assert response.message == GENERIC_NOT_FOUND


def test_metadata_tool_returns_authorized_document(indexed_settings) -> None:
    response = get_document_metadata("hr-grille-salaires", "u004", settings=indexed_settings)
    assert response.found is True
    assert response.doc_id == "hr-grille-salaires"
    assert response.current_version == "1.0"
    assert response.department == "hr"
    assert "rh" in response.allowed_roles
    assert response.versions


def test_metadata_tool_handles_versions(indexed_settings) -> None:
    response = get_document_metadata("fin-budget-2026", "u005", settings=indexed_settings)
    assert response.found is True
    assert response.current_version == "2.0"
    statuses = {version.version: version.status for version in response.versions}
    assert statuses == {"2.0": "current", "1.0": "superseded"}


def test_metadata_tool_anonymous_only_public(indexed_settings) -> None:
    public = get_document_metadata("it-support", settings=indexed_settings)
    assert public.found is True
    internal = get_document_metadata("hr-conges-payes", settings=indexed_settings)
    assert internal.found is False


def test_metadata_tool_unknown_document_is_generic(indexed_settings) -> None:
    response = get_document_metadata("does-not-exist", "u007", settings=indexed_settings)
    assert response.found is False
    assert response.message == GENERIC_NOT_FOUND
