"""Tests that call the MCP tools directly and through the FastMCP registry."""

from __future__ import annotations

import pytest

from src.mcp_server import server
from src.schemas import DocumentMetadataResponse, PermissionResponse, SearchResponse

EXPECTED_TOOLS = ["get_document_metadata", "get_user_permissions", "search_documents"]


@pytest.fixture()
def mcp_settings(monkeypatch, indexed_settings):
    """Make the MCP tool functions use the temporary indexed settings."""
    monkeypatch.setattr(server, "get_settings", lambda: indexed_settings)
    return indexed_settings


async def test_server_exposes_exactly_three_tools() -> None:
    tools = await server.mcp.list_tools()
    assert sorted(tool.name for tool in tools) == EXPECTED_TOOLS


def _structured(output):
    if isinstance(output, tuple):
        return output[1]
    return output.get("structuredContent", output)


async def test_search_tool_via_mcp_protocol(mcp_settings) -> None:
    output = await server.mcp.call_tool(
        "search_documents",
        {"query": "Quel client VPN faut-il utiliser ?", "user_id": "u001", "top_k": 3},
    )
    structured = _structured(output)
    assert isinstance(structured, dict)
    results = structured.get("results", [])
    assert structured["user_id"] == "u001"
    assert any(item["doc_id"] == "it-vpn" for item in results)


def test_search_tool_is_typed(mcp_settings) -> None:
    response = server.search_documents("politique de congés payés", "u001", 3)
    assert isinstance(response, SearchResponse)
    assert response.user_id == "u001"
    assert response.count == len(response.results)


def test_search_tool_does_not_leak_restricted_documents(mcp_settings) -> None:
    response = server.search_documents("grille des salaires niveau L4", "u001", 10)
    blob = " ".join(
        [response.message] + [f"{item.title} {item.snippet}" for item in response.results]
    ).lower()
    assert "grille des salaires" not in blob
    assert "68 000" not in blob
    assert "55 000" not in blob
    assert all(item.doc_id != "hr-grille-salaires" for item in response.results)


def test_search_tool_authorized_user_gets_document(mcp_settings) -> None:
    response = server.search_documents("grille des salaires niveau L4", "u004", 5)
    assert any(item.doc_id == "hr-grille-salaires" for item in response.results)


def test_search_tool_unknown_user_returns_generic_error(mcp_settings) -> None:
    response = server.search_documents("politique de congés", "u999", 5)
    assert response.error == "unknown_user"
    assert response.refused is True
    assert response.count == 0


def test_permissions_tool_is_typed(mcp_settings) -> None:
    response = server.get_user_permissions("u003")
    assert isinstance(response, PermissionResponse)
    assert response.found is True
    assert response.permissions is not None
    assert response.permissions.role == "manager"
    assert "confidential" in response.permissions.allowed_confidentiality


def test_permissions_tool_unknown_user(mcp_settings) -> None:
    response = server.get_user_permissions("u999")
    assert response.found is False
    assert response.permissions is None


def test_metadata_tool_is_typed_and_protective(mcp_settings) -> None:
    unauthorized = server.get_document_metadata("hr-grille-salaires", "u001")
    assert isinstance(unauthorized, DocumentMetadataResponse)
    assert unauthorized.found is False
    assert unauthorized.doc_id is None

    authorized = server.get_document_metadata("hr-grille-salaires", "u004")
    assert authorized.found is True
    assert authorized.current_version == "1.0"


async def test_metadata_tool_via_mcp_protocol(mcp_settings) -> None:
    output = await server.mcp.call_tool(
        "get_document_metadata",
        {"doc_id": "fin-budget-2026", "user_id": "u005"},
    )
    structured = _structured(output)
    assert isinstance(structured, dict)
    assert structured["found"] is True
    assert structured["current_version"] == "2.0"
