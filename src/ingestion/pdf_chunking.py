"""Character-budgeted, page-aware chunking for real PDF documents."""

from __future__ import annotations

from typing import Any

from src.ingestion.chunking import Chunk
from src.ingestion.pdf_load import PdfDocument

ROLE_NAMES = ("employe", "manager", "rh", "finance", "it", "admin")


def _windows(text: str, size: int, overlap: int) -> list[str]:
    """Split text into overlapping windows, preferring word boundaries."""
    if len(text) <= size:
        return [text.strip()] if text.strip() else []
    windows: list[str] = []
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            boundary = text.rfind(" ", start + size // 2, end)
            if boundary > start:
                end = boundary
        window = text[start:end].strip()
        if window:
            windows.append(window)
        if end >= len(text):
            break
        start = max(start + 1, end - overlap)
    return windows


def _version_major(version: str) -> int:
    try:
        return int(version.split(".", 1)[0])
    except ValueError:
        return 0


def chunk_pdf_document(
    document: PdfDocument,
    chunk_size_chars: int = 800,
    overlap_chars: int = 150,
) -> list[Chunk]:
    """Chunk every extracted page while preserving its page number."""
    if chunk_size_chars < 100:
        raise ValueError("chunk_size_chars must be >= 100")
    if not 0 <= overlap_chars < chunk_size_chars:
        raise ValueError("overlap_chars must be >= 0 and smaller than chunk_size_chars")

    metadata = document.metadata
    allowed_roles = [str(role) for role in metadata["allowed_roles"]]
    version = str(metadata["version"])
    chunks: list[Chunk] = []
    for page_number, page_text in document.pages:
        for page_index, text in enumerate(
            _windows(page_text, chunk_size_chars, overlap_chars)
        ):
            index = len(chunks)
            section = f"Page {page_number}"
            chunk_id = (
                f"{document.doc_id}--v{version}--p{page_number:04d}--{index:04d}"
            )
            chunk_metadata: dict[str, Any] = {
                "doc_id": document.doc_id,
                "document_id": document.doc_id,
                "chunk_id": chunk_id,
                "chunk_index": index,
                "page_chunk_index": page_index,
                "title": document.title,
                "department": document.department,
                "confidentiality": str(metadata["confidentiality"]),
                "version": version,
                "version_major": _version_major(version),
                "status": str(metadata["status"]),
                "date": str(metadata.get("date", "")),
                "owner": str(metadata.get("owner", "")),
                "tags": ",".join(str(tag) for tag in metadata.get("tags", []) or []),
                "summary": str(metadata.get("summary", "")),
                "section": section,
                "page_number": page_number,
                "page_count": document.page_count,
                "source_file": document.path.name,
                "source_url": str(metadata.get("source_url", "")),
                "file_type": str(metadata.get("file_type", "pdf")),
                "local_path": str(metadata.get("local_path", "")),
                "allowed_roles": ",".join(allowed_roles),
                "token_estimate": max(1, len(text) // 4),
            }
            for role in ROLE_NAMES:
                chunk_metadata[f"acl_{role}"] = role in allowed_roles
            chunks.append(
                Chunk(
                    chunk_id=chunk_id,
                    doc_id=document.doc_id,
                    title=document.title,
                    version=version,
                    section=section,
                    text=text,
                    embedding_text=f"{document.title} | {section}\n{text}",
                    metadata=chunk_metadata,
                    token_estimate=int(chunk_metadata["token_estimate"]),
                )
            )
    return chunks


def chunk_pdf_documents(
    documents: list[PdfDocument],
    chunk_size_chars: int = 800,
    overlap_chars: int = 150,
) -> list[Chunk]:
    """Chunk a list of PDF documents in deterministic order."""
    chunks: list[Chunk] = []
    for document in documents:
        chunks.extend(
            chunk_pdf_document(
                document,
                chunk_size_chars=chunk_size_chars,
                overlap_chars=overlap_chars,
            )
        )
    return chunks
