"""Load synthetic markdown documents with YAML front matter."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

REQUIRED_FIELDS = (
    "doc_id",
    "title",
    "department",
    "confidentiality",
    "allowed_roles",
    "version",
    "status",
    "date",
    "owner",
)


@dataclass(frozen=True)
class LoadedDocument:
    """A parsed document file (one version)."""

    path: Path
    metadata: dict[str, Any]
    body: str

    @property
    def doc_id(self) -> str:
        return str(self.metadata["doc_id"])

    @property
    def version(self) -> str:
        return str(self.metadata["version"])

    @property
    def status(self) -> str:
        return str(self.metadata["status"])


def parse_document(text: str, path: Path | None = None) -> LoadedDocument:
    """Parse a markdown file with ``---`` YAML front matter."""
    if not text.startswith("---"):
        raise ValueError(f"{path or '<text>'}: missing YAML front matter")
    parts = text.split("---", 2)
    if len(parts) < 3:
        raise ValueError(f"{path or '<text>'}: malformed front matter")
    metadata = yaml.safe_load(parts[1]) or {}
    if not isinstance(metadata, dict):
        raise ValueError(f"{path or '<text>'}: front matter is not a mapping")
    missing = [field for field in REQUIRED_FIELDS if field not in metadata]
    if missing:
        raise ValueError(f"{path or '<text>'}: missing metadata fields {missing}")
    if not isinstance(metadata["allowed_roles"], list) or not metadata["allowed_roles"]:
        raise ValueError(f"{path or '<text>'}: allowed_roles must be a non-empty list")
    return LoadedDocument(path=path or Path("<memory>"), metadata=metadata, body=parts[2].strip())


def load_documents(raw_docs_dir: Path) -> list[LoadedDocument]:
    """Load all ``.md`` files from a directory, sorted for determinism."""
    documents: list[LoadedDocument] = []
    for path in sorted(raw_docs_dir.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        documents.append(parse_document(text, path))
    if not documents:
        raise FileNotFoundError(f"No .md documents found in {raw_docs_dir}")
    return documents
