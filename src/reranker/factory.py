"""Reranker factory (mock, no-op, cross-encoder)."""

from __future__ import annotations

import logging

from src.config import Settings, get_settings
from src.reranker.base import MockReranker, NoOpReranker, Reranker

logger = logging.getLogger(__name__)


def get_reranker(settings: Settings | None = None) -> Reranker:
    """Return the configured reranker.

    ``auto`` only loads a **local** fine-tuned model.  It never downloads a
    model, so startup stays fast and deterministic offline; set
    ``RERANKER_BACKEND=cross-encoder`` to opt into the pretrained model
    (which may be downloaded on first use).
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
    # auto: local fine-tuned model only, otherwise deterministic mock
    if settings.reranker_finetuned_dir.exists():
        try:
            from src.reranker.cross_encoder import CrossEncoderReranker

            return CrossEncoderReranker(settings)
        except Exception as exc:  # missing dependency or invalid model
            logger.warning("Cross-encoder unavailable (%s); using mock reranker", exc)
    return MockReranker()
