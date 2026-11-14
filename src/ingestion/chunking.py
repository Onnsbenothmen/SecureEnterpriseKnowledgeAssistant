"""Section-aware, token-budgeted chunking.

The chunker keeps the markdown section headings so every chunk can be cited
with a meaningful ``section`` label.  Tokens are approximated as
``words * 1.3`` (French text), which avoids pulling a tokenizer dependency
while keeping chunks in the requested 300-500 token range.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from src.ingestion.load import LoadedDocument

TOKENS_PER_WORD = 1.3
_SENTENCE_RE = re.compile(r"(?<=[.!?])\s+")
_HEADING_RE = re.compile(r"^##\s+(.+)$", re.MULTILINE)


@dataclass(frozen=True)
class Chunk:
    """A retrievable passage with the metadata needed for citations and RBAC."""

    chunk_id: str
    doc_id: str
    title: str
    version: str
    section: str
    text: str
    embedding_text: str
    metadata: dict[str, Any]
    token_estimate: int


def _split_sections(body: str) -> list[tuple[str, str]]:
    """Split markdown body into ``(heading, text)`` sections."""
    matches = list(_HEADING_RE.finditer(body))
    if not matches:
        return [("Document", body.strip())]
    sections: list[tuple[str, str]] = []
    for index, match in enumerate(matches):
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(body)
        content = body[start:end].strip()
        if content:
            sections.append((match.group(1).strip(), content))
    return sections or [("Document", body.strip())]


def _sentences(text: str) -> list[str]:
    return [sentence.strip() for sentence in _SENTENCE_RE.split(text) if sentence.strip()]


def _word_count(text: str) -> int:
    return len(text.split())


def chunk_document(
    document: LoadedDocument,
    chunk_size_tokens: int = 420,
    overlap_tokens: int = 60,
) -> list[Chunk]:
    """Split one document version into overlapping chunks.

    The algorithm is a simple sliding window over sentences: it fills a chunk
    until the token budget is reached, then reuses the last sentences (up to the
    overlap budget) for the next chunk.  A single oversized sentence becomes its
    own chunk.
    """
    if chunk_size_tokens < 100:
        raise ValueError("chunk_size_tokens must be >= 100")
    if not 0 <= overlap_tokens < chunk_size_tokens:
        raise ValueError("overlap_tokens must be >= 0 and smaller than chunk_size_tokens")

    max_words = max(30, int(chunk_size_tokens / TOKENS_PER_WORD))
    overlap_words = max(0, int(overlap_tokens / TOKENS_PER_WORD))

    section_pairs = _split_sections(document.body)
    all_headings = {heading for heading, _ in section_pairs}
    units: list[tuple[str, str]] = []
    for heading, text in section_pairs:
        for sentence in _sentences(text):
            units.append((heading, sentence))
    if not units:
        return []

    metadata = document.metadata
    allowed_roles = [str(role) for role in metadata["allowed_roles"]]
    chunks: list[Chunk] = []
    start = 0
    while start < len(units):
        current: list[tuple[str, str]] = []
        words = 0
        end = start
        while end < len(units) and (words < max_words or not current):
            current.append(units[end])
            words += _word_count(units[end][1])
            end += 1

        headings: list[str] = []
        for heading, _ in current:
            if heading not in headings:
                headings.append(heading)
        if set(headings) >= all_headings:
            section = "Document complet"
        else:
            section = " ; ".join(headings)
        text = " ".join(sentence for _, sentence in current)
        index = len(chunks)
        chunk_id = f"{document.doc_id}--v{document.version}--{index:03d}"
        source_file: Path = document.path
        chunk_metadata: dict[str, Any] = {
            "doc_id": document.doc_id,
            "chunk_id": chunk_id,
            "chunk_index": index,
            "title": str(metadata["title"]),
            "department": str(metadata["department"]),
            "confidentiality": str(metadata["confidentiality"]),
            "version": document.version,
            "version_major": int(document.version.split(".")[0]),
            "status": document.status,
            "date": str(metadata["date"]),
            "owner": str(metadata["owner"]),
            "tags": ",".join(str(tag) for tag in metadata.get("tags", [])),
            "summary": str(metadata.get("summary", "")),
            "section": section,
            "allowed_roles": ",".join(allowed_roles),
            "source_file": source_file.name,
            "token_estimate": int(round((words + len(current)) * TOKENS_PER_WORD)),
        }
        for role in ("employe", "manager", "rh", "finance", "it", "admin"):
            chunk_metadata[f"acl_{role}"] = role in allowed_roles

        chunks.append(
            Chunk(
                chunk_id=chunk_id,
                doc_id=document.doc_id,
                title=str(metadata["title"]),
                version=document.version,
                section=section,
                text=text,
                embedding_text=f"{metadata['title']} — {section}\n{text}",
                metadata=chunk_metadata,
                token_estimate=chunk_metadata["token_estimate"],
            )
        )

        if end >= len(units):
            break
        # Reuse the tail of the current chunk as overlap.
        overlap: list[tuple[str, str]] = []
        overlap_count = 0
        for unit in reversed(current):
            if overlap_count >= overlap_words:
                break
            overlap.append(unit)
            overlap_count += _word_count(unit[1])
        start = end - len(overlap) if overlap else end
        if start <= end - len(current):
            start = end
    return chunks


def chunk_documents(
    documents: list[LoadedDocument],
    chunk_size_tokens: int = 420,
    overlap_tokens: int = 60,
) -> list[Chunk]:
    """Chunk a list of documents."""
    chunks: list[Chunk] = []
    for document in documents:
        chunks.extend(
            chunk_document(
                document,
                chunk_size_tokens=chunk_size_tokens,
                overlap_tokens=overlap_tokens,
            )
        )
    return chunks
