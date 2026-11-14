"""Typed state of the LangGraph agent."""

from __future__ import annotations

from typing import Any, TypedDict


class AgentState(TypedDict, total=False):
    """State exchanged between LangGraph nodes.

    Everything is JSON-serialisable (Pydantic models are dumped to dicts) so
    the graph can be inspected, logged and checkpointed.
    """

    user_id: str
    question: str
    original_question: str
    sanitized_question: str
    permissions: dict[str, Any] | None
    injection_detected: bool
    injection_patterns: list[str]
    rewritten_query: str | None
    retrieved: list[dict[str, Any]]
    citations: list[dict[str, Any]]
    answer: str
    refused: bool
    error: str | None
    requested_version: str | None
    effective_status: str
    debug: dict[str, Any]
