"""Tool access for the LangGraph agent.

Two interchangeable implementations are provided:

* :class:`DirectToolbox` calls the service layer in-process (fast, used by the
  Streamlit app and tests).
* :class:`MCPStdioToolbox` spawns the FastMCP server and calls the real MCP
  tools through ``langchain-mcp-adapters`` (used to demonstrate MCP).

Both expose the same async API and are async context managers.  Permissions are
always resolved server-side from ``user_id``; the agent cannot inject them.
"""

from __future__ import annotations

import asyncio
import json
import os
import sys
from types import TracebackType
from typing import Any, Protocol, Type

from pydantic import BaseModel

from src.config import PROJECT_ROOT, Settings, get_settings
from src.mcp_server import service
from src.permissions.rbac import UserNotFoundError
from src.schemas import (
    DocumentMetadataResponse,
    PermissionResponse,
    SearchResponse,
)


class ToolboxError(RuntimeError):
    """Raised when a tool cannot be called or returns an unexpected payload."""


class Toolbox(Protocol):
    """Async tool interface shared by the direct and MCP implementations."""

    name: str

    async def __aenter__(self) -> "Toolbox": ...

    async def __aexit__(
        self,
        exc_type: Type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None: ...

    async def search_documents(
        self, query: str, user_id: str, top_k: int = 5
    ) -> SearchResponse: ...

    async def get_user_permissions(self, user_id: str) -> PermissionResponse: ...

    async def get_document_metadata(
        self, doc_id: str, user_id: str = ""
    ) -> DocumentMetadataResponse: ...


class DirectToolbox:
    """In-process toolbox backed by :mod:`src.mcp_server.service`."""

    name = "direct"

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    async def __aenter__(self) -> "DirectToolbox":
        return self

    async def __aexit__(
        self,
        exc_type: Type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        return None

    async def search_documents(
        self, query: str, user_id: str, top_k: int = 5
    ) -> SearchResponse:
        return await asyncio.to_thread(
            service.search_documents,
            query,
            user_id,
            top_k,
            settings=self.settings,
        )

    async def get_user_permissions(self, user_id: str) -> PermissionResponse:
        try:
            permissions = await asyncio.to_thread(
                service.get_user_permissions, user_id, settings=self.settings
            )
        except UserNotFoundError:
            return PermissionResponse(
                found=False, message="Utilisateur inconnu.", permissions=None
            )
        return PermissionResponse(
            found=True, message="Permissions résolues.", permissions=permissions
        )

    async def get_document_metadata(
        self, doc_id: str, user_id: str = ""
    ) -> DocumentMetadataResponse:
        return await asyncio.to_thread(
            service.get_document_metadata,
            doc_id,
            user_id,
            settings=self.settings,
        )


def _coerce_payload(payload: Any) -> Any:
    """Extract structured data from common LangChain MCP tool results."""
    if isinstance(payload, BaseModel):
        return payload
    if isinstance(payload, (tuple, list)):
        if not payload:
            raise ToolboxError("MCP tool returned an empty content list")
        payload = payload[0]
    if isinstance(payload, dict):
        if "structuredContent" in payload:
            return payload["structuredContent"]
        if "structured_content" in payload:
            return payload["structured_content"]
        if payload.get("type") == "text" and isinstance(payload.get("text"), str):
            try:
                return json.loads(payload["text"])
            except json.JSONDecodeError as exc:
                raise ToolboxError(
                    f"MCP text content is not JSON: {payload['text'][:200]}"
                ) from exc
        return payload
    if isinstance(payload, str):
        try:
            return json.loads(payload)
        except json.JSONDecodeError as exc:
            raise ToolboxError(f"MCP tool returned a non-JSON payload: {payload[:200]}") from exc
    raise ToolboxError(f"Unsupported MCP tool payload: {type(payload)!r}")


def _validate(model: Type[BaseModel], payload: Any) -> Any:
    data = _coerce_payload(payload)
    if isinstance(data, model):
        return data
    try:
        return model.model_validate(data)
    except Exception as exc:  # pydantic ValidationError
        raise ToolboxError(f"Invalid MCP tool payload for {model.__name__}: {exc}") from exc


class MCPStdioToolbox:
    """Toolbox that calls the three tools through a real MCP stdio server."""

    name = "stdio"

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self._tools: dict[str, Any] = {}
        self._client: Any | None = None

    async def __aenter__(self) -> "MCPStdioToolbox":
        try:
            from langchain_mcp_adapters.client import MultiServerMCPClient
        except ImportError as exc:  # pragma: no cover - dependency guard
            raise ToolboxError(
                "langchain-mcp-adapters is required for the stdio transport"
            ) from exc

        env = os.environ.copy()
        env["PYTHONPATH"] = os.pathsep.join(
            part for part in (str(PROJECT_ROOT), env.get("PYTHONPATH", "")) if part
        )
        self._client = MultiServerMCPClient(
            {
                "seka": {
                    "transport": "stdio",
                    "command": sys.executable,
                    "args": ["-m", "src.mcp_server.server"],
                    "cwd": str(PROJECT_ROOT),
                    "env": env,
                }
            }
        )
        tools = await self._client.get_tools()
        self._tools = {tool.name: tool for tool in tools}
        missing = {"search_documents", "get_user_permissions", "get_document_metadata"} - set(
            self._tools
        )
        if missing:
            raise ToolboxError(f"MCP server did not expose: {sorted(missing)}")
        return self

    async def __aexit__(
        self,
        exc_type: Type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self._tools.clear()
        self._client = None
        return None

    async def _call(self, tool_name: str, arguments: dict[str, Any]) -> Any:
        tool = self._tools.get(tool_name)
        if tool is None:
            raise ToolboxError(f"MCP tool not loaded: {tool_name}")
        try:
            return await tool.ainvoke(arguments)
        except Exception as exc:
            raise ToolboxError(f"MCP call {tool_name} failed: {exc}") from exc

    async def search_documents(
        self, query: str, user_id: str, top_k: int = 5
    ) -> SearchResponse:
        payload = await self._call(
            "search_documents", {"query": query, "user_id": user_id, "top_k": top_k}
        )
        return _validate(SearchResponse, payload)

    async def get_user_permissions(self, user_id: str) -> PermissionResponse:
        payload = await self._call("get_user_permissions", {"user_id": user_id})
        return _validate(PermissionResponse, payload)

    async def get_document_metadata(
        self, doc_id: str, user_id: str = ""
    ) -> DocumentMetadataResponse:
        payload = await self._call(
            "get_document_metadata", {"doc_id": doc_id, "user_id": user_id}
        )
        return _validate(DocumentMetadataResponse, payload)


def create_toolbox(settings: Settings | None = None) -> Toolbox:
    """Create the toolbox selected by ``MCP_TRANSPORT``."""
    settings = settings or get_settings()
    if settings.mcp_transport == "stdio":
        return MCPStdioToolbox(settings)
    return DirectToolbox(settings)
