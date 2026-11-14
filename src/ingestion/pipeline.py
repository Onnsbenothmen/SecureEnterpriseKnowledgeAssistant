"""Ingestion CLI: build the Chroma index and run a baseline query.

Usage::

    python -m src.ingestion.pipeline
    python -m src.ingestion.pipeline --query "Combien de jours de congés ?" --answer
    python -m src.ingestion.pipeline --rebuild --embedding-backend hash
"""

from __future__ import annotations

import argparse
import json

from src.agent.basic_rag import answer_to_dict, basic_answer
from src.config import get_settings
from src.ingestion.embeddings import get_embedder
from src.ingestion.store import VectorStore, build_index, load_index_manifest


def main() -> None:
    """Entry point for ingestion and baseline retrieval."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rebuild", action="store_true", default=True)
    parser.add_argument("--no-rebuild", dest="rebuild", action="store_false")
    parser.add_argument("--embedding-backend", default=None, choices=["auto", "hash", "sentence-transformers"])
    parser.add_argument("--query", default=None, help="Optional question to run after indexing.")
    parser.add_argument("--top-k", type=int, default=None)
    parser.add_argument("--answer", action="store_true", help="Produce an extractive baseline answer.")
    parser.add_argument("--json", action="store_true", help="Print JSON instead of text.")
    args = parser.parse_args()

    settings = get_settings()
    embedder = get_embedder(settings, backend=args.embedding_backend)
    if args.rebuild:
        manifest = build_index(settings, embedder=embedder, rebuild=True)
    else:
        manifest = load_index_manifest(settings)
        if not manifest:
            manifest = build_index(settings, embedder=embedder, rebuild=True)

    store = VectorStore(settings)
    if args.json:
        print(json.dumps({"manifest": manifest, "chunks_in_store": store.count()}, indent=2))
    else:
        print("Index built:")
        print(json.dumps(manifest, indent=2, ensure_ascii=False))
        print(f"Chunks in store: {store.count()}")

    if args.query:
        if args.answer:
            result = basic_answer(
                args.query,
                settings=settings,
                embedder=embedder,
                top_k=args.top_k,
            )
            if args.json:
                print(json.dumps(answer_to_dict(result), indent=2, ensure_ascii=False))
            else:
                print("\n=== Baseline answer (RBAC not applied in Phase 2) ===")
                print(result.answer)
        else:
            hits = store.query(
                embedder.embed_query(args.query),
                top_k=args.top_k or settings.default_top_k,
                where={"status": settings.default_status},
            )
            print("\n=== Retrieved chunks ===")
            for hit in hits:
                print(f"{hit.score:+.4f}  {hit.citation}")
                print(f"         {hit.text[:180]}...")


if __name__ == "__main__":
    main()
