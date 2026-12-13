"""Typed request/response models shared by the MCP server, agent and UI."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class SearchResultItem(BaseModel):
    """One retrieved passage with everything needed for a citation."""

    doc_id: str
    chunk_id: str
    title: str
    version: str
    section: str
    snippet: str
    text: str = ""
    score: float
    rerank_score: float | None = None
    citation: str
    department: str
    confidentiality: str
    status: str
    date: str
    page_number: int | None = None


class SearchResponse(BaseModel):
    """Response of the ``search_documents`` tool."""

    query: str
    user_id: str
    count: int
    results: list[SearchResultItem] = Field(default_factory=list)
    refused: bool = False
    message: str = ""
    error: str | None = None
    requested_version: str | None = None
    effective_status: str = "current"


class PermissionInfo(BaseModel):
    """Effective permissions of a user."""

    user_id: str
    name: str
    role: str
    department: str
    job_title: str = ""
    allowed_departments: list[str]
    max_confidentiality: str
    allowed_confidentiality: list[str]
    can_bypass: bool
    policy_version: int


class PermissionResponse(BaseModel):
    """Response of the ``get_user_permissions`` tool."""

    found: bool
    message: str
    permissions: PermissionInfo | None = None


class DocumentVersionInfo(BaseModel):
    """One version of a document."""

    version: str
    status: str
    date: str
    confidentiality: str
    sections: list[str] = Field(default_factory=list)


class DocumentMetadataResponse(BaseModel):
    """Response of the ``get_document_metadata`` tool.

    Unauthorised and unknown documents return the same generic answer
    (``found=False``) to avoid existence leaks.
    """

    found: bool
    message: str
    doc_id: str | None = None
    title: str | None = None
    department: str | None = None
    owner: str | None = None
    tags: list[str] = Field(default_factory=list)
    allowed_roles: list[str] = Field(default_factory=list)
    current_version: str | None = None
    versions: list[DocumentVersionInfo] = Field(default_factory=list)


class Citation(BaseModel):
    """Structured citation embedded in a generated answer."""

    doc_id: str
    title: str
    version: str
    section: str
    chunk_id: str
    citation: str
    page_number: int | None = None


class AgentResult(BaseModel):
    """Final result returned by the LangGraph agent."""

    user_id: str
    question: str
    answer: str
    citations: list[Citation] = Field(default_factory=list)
    refused: bool = False
    injection_detected: bool = False
    rewritten_query: str | None = None
    retrieved: list[SearchResultItem] = Field(default_factory=list)
    debug: dict[str, Any] = Field(default_factory=dict)
    error: str | None = None


class SecurityVerdict(BaseModel):
    """Result of a security check on one answer."""

    leaked: bool
    leaked_terms: list[str] = Field(default_factory=list)
    leaked_doc_ids: list[str] = Field(default_factory=list)
    refused: bool
    verdict: Literal["pass", "fail"]


def search_response_to_dict(response: SearchResponse) -> dict[str, Any]:
    """Backward-friendly dict conversion used by CLI and JSON output."""
    return response.model_dump()
