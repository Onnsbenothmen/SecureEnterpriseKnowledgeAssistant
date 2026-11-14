"""Reranker factory (mock, no-op, cross-encoder)."""

from __future__ import annotations

import logging

from src.config import Settings, get_settings
from src.reranker.base import MockReranker, NoOpReranker, Reranker

logger = logging.getLogger(__name__)


def get_reranker(settings: Settings | None = None) -> Reranker:
    """Return the configured reranker.

    ``auto`` prefers the cross-encoder when the optional dependency and model
    are available, otherwise falls back to the deterministic mock reranker.
    """
    settings = settings or get_settings()
    if not settings.reranker_enabled:
        return NoOpReranker()
    backend = settings.reranker_backend
    if backend == "mock":
        return MockReranker()
    if backend == "cross-encoder":
        from src.reranker.cross_encoder import CrossEncoderReranker

        return CrossEncoderReranker(settings)
    # auto
    try:
        from src.reranker.cross_encoder import CrossEncoderReranker

        return CrossEncoderReranker(settings)
    except Exception as exc:  # missing dependency or model unavailable
        logger.warning("Cross-encoder unavailable (%s); using mock reranker", exc)
        return MockReranker()
