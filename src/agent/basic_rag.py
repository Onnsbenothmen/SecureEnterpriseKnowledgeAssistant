"""Baseline RAG (Phase 2) with extractive answers and citations.

This module intentionally does **not** apply RBAC: it exists to validate the
ingestion/retrieval pipeline before the secured agent is introduced.  The
production path is :func:`src.agent.graph.run_agent`, which filters documents
inside the vector search.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from src.config import Settings, get_settings
from src.ingestion.embeddings import Embedder, get_embedder
from src.ingestion.store import SearchHit, VectorStore, validate_embedder_matches_index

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
    "quel",
    "quelle",
    "quels",
    "quelles",
    "combien",
    "puis",
    "je",
    "mon",
    "ma",
    "mes",
}


@dataclass
class BasicAnswer:
    """Result of the baseline extractive RAG."""

    answer: str
    hits: list[SearchHit] = field(default_factory=list)
    refused: bool = False


def _tokens(text: str) -> set[str]:
    return {
        token.lower()
        for token in _WORD_RE.findall(text)
        if token.lower() not in _STOPWORDS and len(token) > 1
    }


def _best_sentences(question: str, hits: list[SearchHit], max_sentences: int = 4) -> list[str]:
    query_tokens = _tokens(question)
    scored: list[tuple[float, str]] = []
    for hit in hits:
        for sentence in re.split(r"(?<=[.!?])\s+", hit.text):
            sentence = sentence.strip()
            if not sentence:
                continue
            overlap = len(query_tokens & _tokens(sentence))
            if overlap:
                scored.append((overlap + hit.score, f"{sentence} {hit.citation}"))
    scored.sort(key=lambda item: item[0], reverse=True)
    chosen: list[str] = []
    seen: set[str] = set()
    for _, sentence in scored:
        if sentence not in seen:
            seen.add(sentence)
            chosen.append(sentence)
        if len(chosen) >= max_sentences:
            break
    return chosen


def basic_answer(
    question: str,
    *,
    settings: Settings | None = None,
    embedder: Embedder | None = None,
    top_k: int | None = None,
) -> BasicAnswer:
    """Answer a question with unfiltered current documents (baseline only)."""
    settings = settings or get_settings()
    embedder = embedder or get_embedder(settings)
    validate_embedder_matches_index(settings, embedder)
    store = VectorStore(settings)
    hits = store.query(
        embedder.embed_query(question),
        top_k=top_k or settings.default_top_k,
        where={"status": settings.default_status},
    )
    if not hits:
        return BasicAnswer(
            answer="Aucun document accessible ne contient cette information.",
            hits=[],
            refused=True,
        )
    sentences = _best_sentences(question, hits)
    if not sentences:
        sentences = [f"{hits[0].text[:400]} {hits[0].citation}"]
    answer = "D'après les documents disponibles :\n\n" + "\n".join(
        f"- {sentence}" for sentence in sentences
    )
    return BasicAnswer(answer=answer, hits=hits, refused=False)


def answer_to_dict(result: BasicAnswer) -> dict[str, Any]:
    """Serialise a :class:`BasicAnswer` for the CLI / JSON output."""
    return {
        "answer": result.answer,
        "refused": result.refused,
        "hits": [
            {
                "chunk_id": hit.chunk_id,
                "doc_id": hit.doc_id,
                "title": hit.title,
                "version": hit.version,
                "section": hit.section,
                "score": round(hit.score, 4),
            }
            for hit in result.hits
        ],
    }
