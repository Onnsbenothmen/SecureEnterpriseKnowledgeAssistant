"""BM25 (sparse) search and Reciprocal Rank Fusion.

BM25 is computed only over the chunks the user is allowed to read: the same
RBAC ``where`` clause as the dense search is applied first, so neither results
nor IDF statistics depend on forbidden documents.
"""

from __future__ import annotations

import math
import re
import unicodedata
from collections import Counter
from dataclasses import replace

from src.ingestion.store import SearchHit

_STOPWORDS = set(
    "a ai au aux avec ce ces dans de des du elle en est et il ils je la le les leur ma mes mon "
    "ne nos notre ou par pas pour qu que quel quelle quels quelles qui sa se ses son sont sur "
    "un une vos votre y the and for of to is".split()
)


def tokenize(text: str) -> list[str]:
    """Lowercase, strip accents, drop stopwords and a final plural ``s``."""
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    words = [w for w in re.findall(r"[a-z0-9]+", text) if w not in _STOPWORDS]
    return [w[:-1] if len(w) > 3 and w.endswith("s") else w for w in words]


def bm25_search(
    query: str, hits: list[SearchHit], top_k: int, k1: float = 1.2, b: float = 0.75
) -> list[SearchHit]:
    """Rank ``hits`` by BM25; chunks sharing no word with the query are dropped."""
    docs = [tokenize(f"{hit.title} {hit.section} {hit.text}") for hit in hits]
    if not docs:
        return []
    average = sum(len(d) for d in docs) / len(docs) or 1.0
    frequency = Counter(word for d in docs for word in set(d))
    scored = []
    for hit, doc in zip(hits, docs, strict=True):
        counts = Counter(doc)
        score = 0.0
        for word in set(tokenize(query)):
            tf = counts[word]
            if not tf:
                continue
            idf = math.log(1 + (len(docs) - frequency[word] + 0.5) / (frequency[word] + 0.5))
            score += idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * len(doc) / average))
        if score > 0:
            scored.append((score, hit))
    scored.sort(key=lambda item: (-item[0], item[1].chunk_id))
    return [replace(hit, score=score) for score, hit in scored[:top_k]]


def reciprocal_rank_fusion(
    rankings: list[list[SearchHit]], top_k: int, k: int = 60
) -> list[SearchHit]:
    """Fuse ranked lists using only ranks: score = sum of 1 / (k + rank).

    The returned hits keep the fields of their first occurrence (the dense
    ranking should come first so that cosine scores are preserved).
    """
    scores: dict[str, float] = {}
    first: dict[str, SearchHit] = {}
    for ranking in rankings:
        for rank, hit in enumerate(ranking, 1):
            scores[hit.chunk_id] = scores.get(hit.chunk_id, 0.0) + 1 / (k + rank)
            first.setdefault(hit.chunk_id, hit)
    order = sorted(scores, key=lambda chunk_id: (-scores[chunk_id], chunk_id))
    return [first[chunk_id] for chunk_id in order[:top_k]]
