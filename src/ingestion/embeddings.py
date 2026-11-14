"""Embedding backends.

Two implementations are provided:

* :class:`HashEmbedder` -- deterministic hashing-trick embeddings.  No model
  download, no network, always available.  Used by tests and as an offline
  fallback.
* :class:`SentenceTransformerEmbedder` -- real multilingual embeddings
  (``intfloat/multilingual-e5-small`` by default).  Requires the optional
  ``sentence-transformers`` package.

The active backend is configurable through ``EMBEDDING_BACKEND``.
"""

from __future__ import annotations

import hashlib
import logging
import math
import re
from functools import lru_cache
from typing import Protocol

from src.config import Settings, get_settings

logger = logging.getLogger(__name__)

_TOKEN_RE = re.compile(r"[a-zà-ÿ0-9]+", re.IGNORECASE)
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
    "ce",
    "cet",
    "cette",
    "que",
    "qui",
    "the",
    "and",
    "for",
    "with",
    "of",
}


class Embedder(Protocol):
    """Minimal embedding interface used by ingestion and retrieval."""

    name: str
    dim: int

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Embed a batch of passages."""

    def embed_query(self, text: str) -> list[float]:
        """Embed a single user query."""


def _hash_feature(feature: str, dim: int) -> tuple[int, float]:
    digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
    value = int.from_bytes(digest, "big")
    index = value % dim
    sign = 1.0 if (value >> 17) & 1 else -1.0
    return index, sign


class HashEmbedder:
    """Deterministic hashing-trick embedder (tokens + bigrams).

    This is not a semantic model: it mainly captures lexical overlap.  It is
    deliberately used for offline tests and as a graceful fallback, never as a
    claim of production quality.
    """

    def __init__(self, dim: int = 384) -> None:
        self.dim = dim
        self.name = f"hash:{dim}"

    def _vector(self, text: str) -> list[float]:
        tokens = [t.lower() for t in _TOKEN_RE.findall(text) if t.lower() not in _STOPWORDS]
        vector = [0.0] * self.dim
        for position, token in enumerate(tokens):
            index, sign = _hash_feature(token, self.dim)
            vector[index] += sign
            if position > 0:
                bigram = f"{tokens[position - 1]}_{token}"
                index, sign = _hash_feature(bigram, self.dim)
                vector[index] += 0.5 * sign
        norm = math.sqrt(sum(value * value for value in vector)) or 1.0
        return [value / norm for value in vector]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Embed passages with the hashing trick."""
        return [self._vector(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        """Embed a query with the hashing trick."""
        return self._vector(text)


class SentenceTransformerEmbedder:
    """Multilingual sentence-transformers backend (E5 prefixes handled)."""

    def __init__(
        self,
        model_name: str,
        device: str = "cpu",
        query_prefix: str = "query: ",
        passage_prefix: str = "passage: ",
        batch_size: int = 32,
    ) -> None:
        from sentence_transformers import SentenceTransformer  # lazy, optional

        self.model_name = model_name
        self.device = device
        self.query_prefix = query_prefix
        self.passage_prefix = passage_prefix
        self.batch_size = batch_size
        self._model = SentenceTransformer(model_name, device=device)
        self.dim = int(self._model.get_sentence_embedding_dimension())
        self.name = f"sentence-transformers:{model_name}"

    def _encode(self, texts: list[str]) -> list[list[float]]:
        vectors = self._model.encode(
            texts,
            batch_size=self.batch_size,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return [list(map(float, vector)) for vector in vectors]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Embed passages with the E5 ``passage:`` prefix."""
        return self._encode([self.passage_prefix + text for text in texts])

    def embed_query(self, text: str) -> list[float]:
        """Embed a query with the E5 ``query:`` prefix."""
        return self._encode([self.query_prefix + text])[0]


def create_embedder(
    settings: Settings | None = None,
    backend: str | None = None,
) -> Embedder:
    """Create an embedder according to configuration.

    ``auto`` tries sentence-transformers and falls back to the hash embedder
    with a warning.  Explicit ``sentence-transformers`` never silently falls
    back, which keeps benchmarking honest.
    """
    settings = settings or get_settings()
    backend = backend or settings.embedding_backend
    if backend in {"auto", "sentence-transformers"}:
        try:
            return SentenceTransformerEmbedder(
                model_name=settings.embedding_model,
                device=settings.embedding_device,
                query_prefix=settings.embedding_query_prefix,
                passage_prefix=settings.embedding_passage_prefix,
                batch_size=settings.embedding_batch_size,
            )
        except Exception as exc:  # ImportError, model download error, ...
            if backend == "sentence-transformers":
                raise
            logger.warning(
                "sentence-transformers unavailable (%s); falling back to HashEmbedder", exc
            )
    return HashEmbedder(dim=settings.embedding_dim)


@lru_cache(maxsize=4)
def _cached_embedder(
    backend: str,
    model_name: str,
    device: str,
    dim: int,
    query_prefix: str,
    passage_prefix: str,
    batch_size: int,
) -> Embedder:
    settings = Settings(
        embedding_backend=backend,  # type: ignore[arg-type]
        embedding_model=model_name,
        embedding_device=device,
        embedding_dim=dim,
        embedding_query_prefix=query_prefix,
        embedding_passage_prefix=passage_prefix,
        embedding_batch_size=batch_size,
    )
    return create_embedder(settings=settings, backend=backend)


def get_embedder(
    settings: Settings | None = None,
    backend: str | None = None,
) -> Embedder:
    """Return a cached embedder for the current configuration."""
    settings = settings or get_settings()
    backend = backend or settings.embedding_backend
    return _cached_embedder(
        backend,
        settings.embedding_model,
        settings.embedding_device,
        settings.embedding_dim,
        settings.embedding_query_prefix,
        settings.embedding_passage_prefix,
        settings.embedding_batch_size,
    )


def clear_embedder_cache() -> None:
    """Clear the embedder cache (tests / model switches)."""
    _cached_embedder.cache_clear()
