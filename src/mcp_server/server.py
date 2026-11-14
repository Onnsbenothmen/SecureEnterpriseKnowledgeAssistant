"""FastMCP server exposing exactly three tools.

Run with::

    python -m src.mcp_server.server

The server uses the stdio transport, which is what MCP clients such as Claude
Desktop or the ``langchain-mcp-adapters`` client expect.

Security notes
--------------
* ``search_documents`` resolves permissions from ``user_id`` **on the server**.
  The LLM cannot supply its own permission set.
* ``get_document_metadata`` returns the same generic answer for unknown and
  unauthorised documents.
* ``top_k`` is clamped server-side to protect the context window.
"""

from __future__ import annotations

import asyncio
import logging

# Pre-import heavy runtime dependencies before the MCP event loop starts.
# Chroma pulls in numpy, and importing it from inside a tool call can stall on
# Windows when the process was spawned by an MCP client.
import chromadb  # noqa: F401
import numpy  # noqa: F401
from mcp.server.fastmcp import FastMCP

from src.config import get_settings
from src.mcp_server import service
from src.permissions.rbac import UserNotFoundError
from src.schemas import (
    DocumentMetadataResponse,
    PermissionResponse,
    SearchResponse,
)

logger = logging.getLogger(__name__)

mcp = FastMCP(
    "secure-enterprise-knowledge-assistant",
    instructions=(
        "Assistant documentaire d'entreprise. Utilisez search_documents avec "
        "l'identifiant de l'utilisateur pour rechercher des documents auxquels il a accès. "
        "Ne demandez jamais à l'utilisateur de fournir ses permissions."
    ),
)


def search_documents(query: str, user_id: str, top_k: int = 5) -> SearchResponse:
    """Search company documents the user is authorized to read.

    Args:
        query: Natural-language search query (French or English).
        user_id: Employee identifier (e.g. ``u001``); permissions are resolved
            server-side from this identifier.
        top_k: Maximum number of passages to return (1-20, clamped).

    Returns:
        A typed response containing authorized passages, citation metadata and
        a generic refusal message when nothing accessible matches. Restricted
        documents are never mentioned or returned.
    """
    settings = get_settings()
    try:
        return service.search_documents(
            query=query,
            user_id=user_id,
            top_k=top_k,
            settings=settings,
        )
    except UserNotFoundError:
        return SearchResponse(
            query=query,
            user_id=user_id,
            count=0,
            refused=True,
            message=service.GENERIC_REFUSAL,
            error="unknown_user",
        )
    except Exception as exc:  # pragma: no cover - defensive tool boundary
        logger.exception("search_documents failed")
        return SearchResponse(
            query=query,
            user_id=user_id,
            count=0,
            refused=True,
            message=service.GENERIC_REFUSAL,
            error=type(exc).__name__,
        )


def get_user_permissions(user_id: str) -> PermissionResponse:
    """Return the effective RBAC permissions of a user.

    Args:
        user_id: Employee identifier (e.g. ``u004``).

    Returns:
        Role, allowed departments, allowed confidentiality levels and whether
        the role has an administrative bypass.
    """
    settings = get_settings()
    try:
        permissions = service.get_user_permissions(user_id, settings=settings)
    except UserNotFoundError:
        return PermissionResponse(
            found=False,
            message="Utilisateur inconnu.",
            permissions=None,
        )
    return PermissionResponse(
        found=True,
        message="Permissions résolues.",
        permissions=permissions,
    )


def get_document_metadata(doc_id: str, user_id: str = "") -> DocumentMetadataResponse:
    """Return metadata for a document the caller is allowed to see.

    Args:
        doc_id: Logical document identifier (e.g. ``hr-conges-payes``).
        user_id: Optional employee identifier. If omitted, only ``public``
            documents are returned.

    Returns:
        Document metadata and the list of versions when authorized. Unknown
        and unauthorized documents share the same generic ``found=False``
        response to avoid leaking their existence.
    """
    settings = get_settings()
    try:
        return service.get_document_metadata(doc_id, user_id=user_id, settings=settings)
    except Exception:  # pragma: no cover - defensive tool boundary
        logger.exception("get_document_metadata failed")
        return DocumentMetadataResponse(
            found=False, message=service.GENERIC_NOT_FOUND
        )


async def _mcp_search_documents(
    query: str, user_id: str, top_k: int = 5
) -> SearchResponse:
    """Search company documents the user is authorized to read."""
    return await asyncio.to_thread(search_documents, query, user_id, top_k)


async def _mcp_get_user_permissions(user_id: str) -> PermissionResponse:
    """Return the effective RBAC permissions of a user."""
    return await asyncio.to_thread(get_user_permissions, user_id)


async def _mcp_get_document_metadata(
    doc_id: str, user_id: str = ""
) -> DocumentMetadataResponse:
    """Return metadata for a document the caller is allowed to see."""
    return await asyncio.to_thread(get_document_metadata, doc_id, user_id)


# Heavy optional dependencies (Chroma, torch, sentence-transformers) are
# imported on first use.  Running the synchronous service in a worker thread
# keeps the MCP event loop responsive and avoids slow imports on the loop
# thread on Windows.
for _name, _tool in (
    ("search_documents", _mcp_search_documents),
    ("get_user_permissions", _mcp_get_user_permissions),
    ("get_document_metadata", _mcp_get_document_metadata),
):
    mcp.add_tool(_tool, name=_name, structured_output=True)

TOOL_NAMES = ("search_documents", "get_user_permissions", "get_document_metadata")


def _warm_up() -> None:
    """Load the embedding backend before the MCP event loop starts.

    Importing torch / sentence-transformers from inside a tool call can take
    minutes (or stall) on Windows when the process is spawned by an MCP client.
    Loading the cached embedder here keeps the first query fast; failures are
    non-fatal because the hash fallback exists for offline environments.
    """
    settings = get_settings()
    if settings.embedding_backend == "hash":
        return
    try:
        from src.ingestion.embeddings import get_embedder

        get_embedder(settings)
        logger.info("Embedding backend warmed up: %s", settings.embedding_model)
    except Exception:
        logger.exception("Embedding warm-up failed; the first query may be slower")


def main() -> None:
    """Run the MCP server over stdio."""
    logging.basicConfig(level=get_settings().log_level)
    _warm_up()
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
