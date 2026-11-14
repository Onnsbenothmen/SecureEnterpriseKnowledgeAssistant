"""Reranker interface and lightweight implementations."""

from __future__ import annotations

import re
from typing import Protocol

from src.ingestion.store import SearchHit

_WORD_RE = re.compile(r"[a-zà-ÿ0-9]+", re.IGNORECASE)
_STOPWORDS = {
    "le",
    "la",
    "les",
    "de",
    "des",
    "du",
    "un",
    "une",
    "et",
    "ou",
    "à",
    "au",
    "aux",
    "en",
    "dans",
    "sur",
    "pour",
    "par",
    "avec",
    "est",
    "sont",
    "que",
    "qui",
}


def _tokens(text: str) -> set[str]:
    return {
        token.lower()
        for token in _WORD_RE.findall(text)
        if token.lower() not in _STOPWORDS and len(token) > 1
    }


class Reranker(Protocol):
    """Protocol shared by the mock, no-op and cross-encoder rerankers."""

    name: str

    def rerank(
        self, query: str, hits: list[SearchHit], top_k: int | None = None
    ) -> list[tuple[SearchHit, float | None]]:
        """Return ``(hit, rerank_score)`` ordered by decreasing relevance."""


class NoOpReranker:
    """Keep the vector-search order (used when reranking is disabled)."""

    name = "none"

    def rerank(
        self, query: str, hits: list[SearchHit], top_k: int | None = None
    ) -> list[tuple[SearchHit, float | None]]:
        selected = hits[:top_k] if top_k else list(hits)
        return [(hit, None) for hit in selected]


class MockReranker:
    """Deterministic lexical reranker for tests and offline mode."""

    name = "mock"

    def rerank(
        self, query: str, hits: list[SearchHit], top_k: int | None = None
    ) -> list[tuple[SearchHit, float | None]]:
        query_tokens = _tokens(query)
        scored: list[tuple[float, SearchHit]] = []
        for hit in hits:
            hit_tokens = _tokens(hit.text)
            overlap = len(query_tokens & hit_tokens) / (len(query_tokens) or 1)
            # Normalise the vector score from [-1, 1] to [0, 1].
            vector = (hit.score + 1.0) / 2.0
            score = 0.1 * vector + 0.9 * overlap
            scored.append((score, hit))
        scored.sort(key=lambda item: item[0], reverse=True)
        selected = scored[:top_k] if top_k else scored
        return [(hit, score) for score, hit in selected]
