"""Optional sentence-transformers CrossEncoder reranker."""

from __future__ import annotations

from src.config import Settings
from src.ingestion.store import SearchHit


class CrossEncoderReranker:
    """Score query/passage pairs with a pretrained or fine-tuned model."""

    def __init__(self, settings: Settings) -> None:
        from sentence_transformers import CrossEncoder

        model_path = settings.reranker_finetuned_dir
        if not model_path.exists():
            model_path = settings.reranker_model
        self._model = CrossEncoder(str(model_path), device=settings.reranker_device)
        self.name = f"cross-encoder:{model_path}"
        self.batch_size = settings.reranker_batch_size

    def rerank(
        self, query: str, hits: list[SearchHit], top_k: int | None = None
    ) -> list[tuple[SearchHit, float | None]]:
        """Return passages ordered by CrossEncoder relevance score."""
        if not hits:
            return []
        scores = self._model.predict(
            [(query, hit.text) for hit in hits],
            batch_size=self.batch_size,
            show_progress_bar=False,
        )
        ranked = sorted(
            zip(hits, (float(score) for score in scores), strict=False),
            key=lambda item: item[1],
            reverse=True,
        )
        selected = ranked[:top_k] if top_k else ranked
        return [(hit, score) for hit, score in selected]
