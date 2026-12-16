"""Persistent ChromaDB vector store wrapper."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from typing import Any

from src.config import Settings, get_settings
from src.ingestion.chunking import Chunk
from src.ingestion.embeddings import Embedder

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SearchHit:
    """A retrieved passage plus its citation metadata."""

    chunk_id: str
    doc_id: str
    title: str
    version: str
    section: str
    text: str
    score: float
    distance: float
    metadata: dict[str, Any]

    @property
    def citation(self) -> str:
        """Return the canonical citation used in answers and the UI."""
        index = self.metadata.get("chunk_index", "?")
        page = self.metadata.get("page_number")
        section = self.section or (f"Page {page}" if page is not None else "")
        return f"[{self.doc_id} | {self.title} | v{self.version} | {section} #{index}]"


class VectorStore:
    """Thin wrapper around a persistent Chroma collection."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self._client: Any = None

    @property
    def client(self) -> Any:
        """Lazily create the persistent Chroma client."""
        if self._client is None:
            import chromadb
            from chromadb.config import Settings as ChromaSettings

            self.settings.chroma_dir.mkdir(parents=True, exist_ok=True)
            self._client = chromadb.PersistentClient(
                path=str(self.settings.chroma_dir),
                settings=ChromaSettings(anonymized_telemetry=False),
            )
        return self._client

    def reset(self) -> None:
        """Delete the configured collection if it exists."""
        try:
            self.client.delete_collection(self.settings.collection_name)
            logger.info("Deleted existing collection %s", self.settings.collection_name)
        except Exception:
            logger.debug("No existing collection to delete")

    def create(self, embedder_name: str, dim: int) -> Any:
        """Create (or recreate) the collection with cosine distance."""
        return self.client.get_or_create_collection(
            name=self.settings.collection_name,
            metadata={
                "hnsw:space": "cosine",
                "embedder": embedder_name,
                "dim": dim,
            },
        )

    def collection(self) -> Any:
        """Return the current collection (raises if the index is missing)."""
        return self.client.get_collection(self.settings.collection_name)

    def count(self) -> int:
        """Number of indexed chunks."""
        return int(self.collection().count())

    def add_chunks(
        self,
        chunks: list[Chunk],
        embeddings: list[list[float]],
        batch_size: int = 128,
    ) -> None:
        """Add chunks and their pre-computed embeddings to Chroma."""
        if len(chunks) != len(embeddings):
            raise ValueError("chunks and embeddings must have the same length")
        collection = self.collection()
        for start in range(0, len(chunks), batch_size):
            batch = chunks[start : start + batch_size]
            vectors = embeddings[start : start + batch_size]
            collection.add(
                ids=[chunk.chunk_id for chunk in batch],
                documents=[chunk.text for chunk in batch],
                metadatas=[chunk.metadata for chunk in batch],
                embeddings=vectors,
            )

    def query(
        self,
        query_embedding: list[float],
        top_k: int = 5,
        where: dict[str, Any] | None = None,
    ) -> list[SearchHit]:
        """Run a vector search with an optional Chroma metadata filter."""
        collection = self.collection()
        result = collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where=where,
            include=["documents", "metadatas", "distances"],
        )
        ids = (result.get("ids") or [[]])[0]
        documents = (result.get("documents") or [[]])[0]
        metadatas = (result.get("metadatas") or [[]])[0]
        distances = (result.get("distances") or [[]])[0]
        hits: list[SearchHit] = []
        for chunk_id, text, metadata, distance in zip(
            ids, documents, metadatas, distances, strict=False
        ):
            metadata = dict(metadata or {})
            distance = float(distance)
            hits.append(
                SearchHit(
                    chunk_id=chunk_id,
                    doc_id=str(metadata.get("doc_id", "")),
                    title=str(metadata.get("title", "")),
                    version=str(metadata.get("version", "")),
                    section=str(metadata.get("section", "")),
                    text=text or "",
                    score=1.0 - distance,
                    distance=distance,
                    metadata=metadata,
                )
            )
        return hits

    def get_all(self, where: dict[str, Any] | None = None) -> list[SearchHit]:
        """Every chunk matching ``where`` (used by the BM25 search)."""
        result = self.collection().get(where=where, include=["documents", "metadatas"])
        return [
            SearchHit(
                chunk_id=chunk_id,
                doc_id=str(metadata.get("doc_id", "")),
                title=str(metadata.get("title", "")),
                version=str(metadata.get("version", "")),
                section=str(metadata.get("section", "")),
                text=text or "",
                score=0.0,
                distance=1.0,
                metadata=dict(metadata),
            )
            for chunk_id, text, metadata in zip(
                result["ids"], result["documents"], result["metadatas"], strict=True
            )
        ]

    def get_by_doc_id(self, doc_id: str, limit: int = 200) -> list[SearchHit]:
        """Fetch all indexed chunks of a logical document."""
        collection = self.collection()
        result = collection.get(
            where={"doc_id": doc_id},
            limit=limit,
            include=["documents", "metadatas"],
        )
        hits: list[SearchHit] = []
        for chunk_id, text, metadata in zip(
            result.get("ids", []),
            result.get("documents", []),
            result.get("metadatas", []),
            strict=False,
        ):
            metadata = dict(metadata or {})
            hits.append(
                SearchHit(
                    chunk_id=chunk_id,
                    doc_id=str(metadata.get("doc_id", "")),
                    title=str(metadata.get("title", "")),
                    version=str(metadata.get("version", "")),
                    section=str(metadata.get("section", "")),
                    text=text or "",
                    score=0.0,
                    distance=0.0,
                    metadata=metadata,
                )
            )
        return hits


def build_index(
    settings: Settings | None = None,
    embedder: Embedder | None = None,
    rebuild: bool = True,
) -> dict[str, Any]:
    """Load, chunk, embed and index all documents.  Returns the manifest."""
    from src.ingestion.embeddings import get_embedder

    settings = settings or get_settings()
    settings.ensure_directories()
    embedder = embedder or get_embedder(settings)

    source = settings.document_source
    pages = 0
    failed_documents: list[dict[str, str]] = []
    missing_metadata: dict[str, list[str]] = {}
    document_records: list[dict[str, Any]] = []
    if source == "real":
        from src.ingestion.pdf_chunking import chunk_pdf_documents
        from src.ingestion.pdf_load import load_pdf_documents

        loaded = load_pdf_documents(settings)
        documents = loaded.documents
        pages = loaded.pages
        failed_documents = loaded.errors
        missing_metadata = loaded.missing_fields
        chunks = chunk_pdf_documents(
            documents,
            chunk_size_chars=settings.chunk_size_chars,
            overlap_chars=settings.chunk_overlap_chars,
        )
        doc_ids = [document.doc_id for document in documents]
        if len(set(doc_ids)) != len(doc_ids):
            raise RuntimeError(f"Duplicate document_id values: {sorted(doc_ids)}")
        document_records = [
            {
                "doc_id": document.doc_id,
                "source_file": document.path.name,
                "title": document.title,
                "department": document.department,
                "version": document.version,
                "pages": document.page_count,
                "checksum_sha256": document.checksum,
            }
            for document in documents
        ]
    else:
        from src.ingestion.chunking import chunk_documents
        from src.ingestion.load import load_documents

        documents = load_documents(settings.raw_docs_dir)
        chunks = chunk_documents(
            documents,
            chunk_size_tokens=settings.chunk_size_tokens,
            overlap_tokens=settings.chunk_overlap_tokens,
        )
    if not chunks:
        raise RuntimeError("No chunks produced; check the raw documents")

    store = VectorStore(settings)
    if rebuild:
        store.reset()
    store.create(embedder.name, embedder.dim)
    embeddings = embedder.embed_documents([chunk.embedding_text for chunk in chunks])
    store.add_chunks(chunks, embeddings)

    manifest: dict[str, Any] = {
        "source": source,
        "collection_name": settings.collection_name,
        "embedder": embedder.name,
        "embedding_dim": embedder.dim,
        "document_files": len(documents),
        "logical_documents": len({document.doc_id for document in documents}),
        "pages": pages,
        "chunks": len(chunks),
        "chunk_size_chars": settings.chunk_size_chars if source == "real" else None,
        "chunk_overlap_chars": settings.chunk_overlap_chars if source == "real" else None,
        "chunk_size_tokens": settings.chunk_size_tokens if source != "real" else None,
        "chunk_overlap_tokens": settings.chunk_overlap_tokens if source != "real" else None,
        "failed_documents": failed_documents,
        "missing_metadata": missing_metadata,
        "documents": document_records,
        "chroma_dir": str(settings.chroma_dir),
    }
    report = {
        **manifest,
        "documents_with_chunks": [
            {
                **record,
                "chunks": sum(1 for chunk in chunks if chunk.doc_id == record["doc_id"]),
            }
            for record in document_records
        ],
    }
    (settings.results_dir / "ingestion_report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    settings.index_manifest_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    logger.info("Indexed %s chunks from %s files", len(chunks), len(documents))
    return manifest


def load_index_manifest(settings: Settings | None = None) -> dict[str, Any]:
    """Read the index manifest (empty dict if missing)."""
    settings = settings or get_settings()
    if not settings.index_manifest_path.exists():
        return {}
    return json.loads(settings.index_manifest_path.read_text(encoding="utf-8"))


def validate_embedder_matches_index(settings: Settings, embedder: Embedder) -> None:
    """Ensure queries are embedded with the same backend as the index."""
    manifest = load_index_manifest(settings)
    expected = manifest.get("embedder")
    if expected and expected != embedder.name:
        raise RuntimeError(
            "Embedding backend mismatch: index was built with "
            f"{expected!r} but current backend is {embedder.name!r}. "
            "Rebuild the index with `python -m src.ingestion.pipeline --rebuild` "
            "or set EMBEDDING_BACKEND accordingly."
        )
    expected_dim = manifest.get("embedding_dim")
    if expected_dim and int(expected_dim) != embedder.dim:
        raise RuntimeError(
            f"Embedding dimension mismatch: index={expected_dim}, backend={embedder.dim}"
        )
