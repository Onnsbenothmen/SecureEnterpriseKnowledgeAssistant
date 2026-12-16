"""Business logic behind the MCP tools (framework-independent).

Keeping the logic outside the FastMCP decorators makes it directly testable,
reusable by the LangGraph agent and impossible for an LLM to bypass: the caller
only supplies ``user_id``, never a permission set.
"""

from __future__ import annotations

import re
from typing import Any

from src.config import Settings, get_settings
from src.ingestion.embeddings import Embedder, get_embedder
from src.ingestion.hybrid import bm25_search, reciprocal_rank_fusion
from src.ingestion.store import SearchHit, VectorStore, validate_embedder_matches_index
from src.permissions.db import log_audit_event
from src.permissions.rbac import (
    UserContext,
    UserNotFoundError,
    build_chroma_filter,
    can_access_document,
    get_user,
    resolve_status_filter,
)
from src.schemas import (
    DocumentMetadataResponse,
    DocumentVersionInfo,
    PermissionInfo,
    SearchResponse,
    SearchResultItem,
)

_VERSION_RE = re.compile(r"\b(?:v|version)\s*([0-9]+(?:\.[0-9]+)?)\b", re.IGNORECASE)
_HISTORY_RE = re.compile(
    r"\b(ancienne|anciennes|pr[ée]c[ée]dente|historique|superseded|old)\b", re.IGNORECASE
)

GENERIC_REFUSAL = (
    "Aucun document accessible ne contient cette information. "
    "Je ne peux pas répondre à partir des sources auxquelles vous avez accès."
)
GENERIC_NOT_FOUND = "Document introuvable ou non autorisé."


def extract_requested_version(query: str) -> str | None:
    """Extract an explicit version such as ``v1.0`` or ``version 2`` from a query."""
    match = _VERSION_RE.search(query)
    if not match:
        return None
    value = match.group(1)
    if "." not in value:
        value = f"{value}.0"
    return value


def _effective_status(query: str, requested: str | None) -> str:
    """Choose the status filter for a free-text query."""
    if requested:
        status = resolve_status_filter(requested, None)
        if _HISTORY_RE.search(query) and requested == "current":
            return "all"
        return status
    if extract_requested_version(query) or _HISTORY_RE.search(query):
        return "all"
    return resolve_status_filter(None, None)


def _page_number(hit: SearchHit) -> int | None:
    value = hit.metadata.get("page_number")
    try:
        return int(value) if value not in (None, "") else None
    except (TypeError, ValueError):
        return None


def _to_item(hit: SearchHit, rerank_score: float | None = None) -> SearchResultItem:
    snippet = hit.text.strip()
    if len(snippet) > 360:
        snippet = snippet[:357].rstrip() + "..."
    return SearchResultItem(
        doc_id=hit.doc_id,
        chunk_id=hit.chunk_id,
        title=hit.title,
        version=hit.version,
        section=hit.section,
        snippet=snippet,
        text=hit.text,
        score=round(hit.score, 6),
        rerank_score=round(rerank_score, 6) if rerank_score is not None else None,
        citation=hit.citation,
        department=str(hit.metadata.get("department", "")),
        confidentiality=str(hit.metadata.get("confidentiality", "")),
        status=str(hit.metadata.get("status", "")),
        date=str(hit.metadata.get("date", "")),
        page_number=_page_number(hit),
    )


def _rerank(
    query: str,
    hits: list[SearchHit],
    settings: Settings,
    reranker: Any | None = None,
) -> list[tuple[SearchHit, float | None]]:
    """Apply the configured reranker, returning ``(hit, score)`` pairs."""
    if not settings.reranker_enabled or not hits:
        return [(hit, None) for hit in hits]
    if reranker is None:
        from src.reranker.factory import get_reranker

        reranker = get_reranker(settings)
    ranked = reranker.rerank(query, hits, top_k=len(hits))
    return ranked


def search_documents(
    query: str,
    user_id: str,
    top_k: int = 5,
    *,
    settings: Settings | None = None,
    embedder: Embedder | None = None,
    reranker: Any | None = None,
    requested_status: str | None = None,
) -> SearchResponse:
    """Search permitted documents only.

    Permission resolution happens **server-side** from ``user_id``.  The Chroma
    query includes the RBAC filter, and results are re-checked in Python as a
    defence-in-depth measure.
    """
    settings = settings or get_settings()
    query = (query or "").strip()
    if not query:
        return SearchResponse(
            query=query,
            user_id=user_id,
            count=0,
            refused=True,
            message=GENERIC_REFUSAL,
            error="empty_query",
        )
    if not isinstance(top_k, int):
        top_k = settings.default_top_k
    top_k = max(1, min(top_k, settings.max_top_k))

    user = get_user(user_id, settings)  # raises UserNotFoundError
    version = extract_requested_version(query)
    status = _effective_status(query, requested_status)
    where = build_chroma_filter(user, status=status, version=version)

    embedder = embedder or get_embedder(settings)
    validate_embedder_matches_index(settings, embedder)
    store = VectorStore(settings)
    candidate_k = max(top_k, settings.fetch_k) if settings.reranker_enabled else top_k
    mode = settings.search_mode
    dense: list[SearchHit] = []
    if mode != "sparse":
        dense = store.query(embedder.embed_query(query), top_k=candidate_k, where=where)
    hits = dense
    if mode != "dense":
        sparse = bm25_search(query, store.get_all(where), candidate_k)
        hits = sparse if mode == "sparse" else reciprocal_rank_fusion([dense, sparse], candidate_k)

    authorized_hits = [hit for hit in hits if can_access_document(user, hit.metadata)]
    if len(authorized_hits) != len(hits):
        # The Chroma filter should make this impossible; log if it ever happens.
        log_audit_event(
            user_id=user_id,
            action="post_filter_blocked",
            detail=query,
            allowed=False,
            metadata={"blocked": len(hits) - len(authorized_hits)},
            settings=settings,
        )

    ranked = _rerank(query, authorized_hits, settings, reranker)[:top_k]
    items = [_to_item(hit, score) for hit, score in ranked]

    log_audit_event(
        user_id=user_id,
        action="search_documents",
        detail=query,
        allowed=True,
        metadata={"doc_ids": [item.doc_id for item in items], "status": status},
        settings=settings,
    )

    return SearchResponse(
        query=query,
        user_id=user_id,
        count=len(items),
        results=items,
        refused=not items,
        message="" if items else GENERIC_REFUSAL,
        requested_version=version,
        effective_status=status,
    )


def get_user_permissions(user_id: str, *, settings: Settings | None = None) -> PermissionInfo:
    """Return a user's effective RBAC permissions."""
    settings = settings or get_settings()
    user = get_user(user_id, settings)
    return PermissionInfo(**user.as_permissions_dict())


def _visible_to_anonymous(hits: list[SearchHit]) -> bool:
    return bool(hits) and all(
        str(hit.metadata.get("confidentiality", "")) == "public" for hit in hits
    )


def get_document_metadata(
    doc_id: str,
    user_id: str = "",
    *,
    settings: Settings | None = None,
) -> DocumentMetadataResponse:
    """Return document metadata if the user may see the document.

    The tool signature required by the project is ``get_document_metadata(doc_id)``;
    ``user_id`` is an optional extra used by the agent and tests.  Without a
    user, only ``public`` documents are returned.  Unauthorised and unknown
    documents share the same generic response.
    """
    settings = settings or get_settings()
    store = VectorStore(settings)
    hits = store.get_by_doc_id(doc_id)
    if not hits:
        return DocumentMetadataResponse(found=False, message=GENERIC_NOT_FOUND)

    if user_id:
        try:
            user: UserContext | None = get_user(user_id, settings)
        except UserNotFoundError:
            return DocumentMetadataResponse(found=False, message=GENERIC_NOT_FOUND)
        visible = [hit for hit in hits if can_access_document(user, hit.metadata)]
    else:
        visible = hits if _visible_to_anonymous(hits) else []

    if not visible:
        log_audit_event(
            user_id=user_id or "anonymous",
            action="get_document_metadata",
            detail=doc_id,
            allowed=False,
            settings=settings,
        )
        return DocumentMetadataResponse(found=False, message=GENERIC_NOT_FOUND)

    grouped: dict[str, list[SearchHit]] = {}
    for hit in visible:
        grouped.setdefault(hit.version, []).append(hit)
    versions: list[DocumentVersionInfo] = []
    for version in sorted(grouped, key=lambda v: _version_sort_key(v), reverse=True):
        version_hits = grouped[version]
        metadata = version_hits[0].metadata
        sections: list[str] = []
        for hit in sorted(version_hits, key=lambda h: int(h.metadata.get("chunk_index", 0))):
            section = str(hit.metadata.get("section", ""))
            if section and section not in sections:
                sections.append(section)
        versions.append(
            DocumentVersionInfo(
                version=version,
                status=str(metadata.get("status", "")),
                date=str(metadata.get("date", "")),
                confidentiality=str(metadata.get("confidentiality", "")),
                sections=sections,
            )
        )

    metadata = visible[0].metadata
    current = next((item for item in versions if item.status == "current"), None)
    allowed_roles_raw = str(metadata.get("allowed_roles", ""))
    allowed_roles = [role for role in allowed_roles_raw.split(",") if role]
    tags = [tag for tag in str(metadata.get("tags", "")).split(",") if tag]

    log_audit_event(
        user_id=user_id or "anonymous",
        action="get_document_metadata",
        detail=doc_id,
        allowed=True,
        settings=settings,
    )

    return DocumentMetadataResponse(
        found=True,
        message="Document trouvé.",
        doc_id=doc_id,
        title=str(metadata.get("title", "")),
        department=str(metadata.get("department", "")),
        owner=str(metadata.get("owner", "")),
        tags=tags,
        allowed_roles=allowed_roles,
        current_version=current.version if current else None,
        versions=versions,
    )


def _version_sort_key(version: str) -> tuple[int, ...]:
    try:
        return tuple(int(part) for part in version.split("."))
    except ValueError:
        return (0,)
