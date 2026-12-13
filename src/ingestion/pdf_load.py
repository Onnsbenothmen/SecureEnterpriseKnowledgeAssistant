"""Load the real public PDF corpus described by ``data/metadata.json``.

The source metadata is intentionally treated as read-only input.  Missing
document-level fields are derived with safe defaults and reported, while
page-level fields (``page_number``) are left to the chunker because a document
contains many pages.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from src.config import PROJECT_ROOT, Settings

DEPARTMENT_ALIASES: dict[str, str] = {
    "hr": "hr",
    "human resources": "hr",
    "it": "it",
    "finance": "finance",
    "general": "policy",
    "policy": "policy",
}
ROLE_ALIASES: dict[str, str] = {
    "admin": "admin",
    "hr": "rh",
    "rh": "rh",
    "it": "it",
    "finance": "finance",
    "general": "general",
}
ROLE_ORDER = ["admin", "manager", "rh", "finance", "it", "employe"]
CONFIDENTIALITY_LEVELS = {"public", "internal", "confidential", "restricted"}
DERIVED_FIELDS = (
    "document_id",
    "source_url",
    "file_type",
    "confidentiality",
    "page_count",
    "owner",
    "date",
    "status",
)
_SLUG_RE = re.compile(r"[^a-z0-9]+")


@dataclass(frozen=True)
class PdfDocument:
    """One real PDF version with extracted page texts."""

    doc_id: str
    path: Path
    source_metadata: dict[str, Any]
    metadata: dict[str, Any]
    pages: list[tuple[int, str]]
    page_count: int
    checksum: str
    missing_fields: tuple[str, ...] = ()

    @property
    def title(self) -> str:
        return str(self.metadata["title"])

    @property
    def department(self) -> str:
        return str(self.metadata["department"])

    @property
    def version(self) -> str:
        return str(self.metadata["version"])


@dataclass
class PdfLoadResult:
    """Extraction result plus non-fatal failures for the ingestion report."""

    documents: list[PdfDocument] = field(default_factory=list)
    errors: list[dict[str, str]] = field(default_factory=list)
    discovered: int = 0

    @property
    def pages(self) -> int:
        return sum(document.page_count for document in self.documents)

    @property
    def missing_fields(self) -> dict[str, list[str]]:
        return {
            document.doc_id: list(document.missing_fields)
            for document in self.documents
            if document.missing_fields
        }


def _slug(value: str) -> str:
    return _SLUG_RE.sub("-", value.lower()).strip("-")


def _clean_text(value: Any) -> str:
    return " ".join(str(value or "").replace("\x00", " ").split())


def _normalise_version(value: Any) -> str:
    if isinstance(value, bool):
        value = int(value)
    if isinstance(value, (int, float)):
        text = f"{value:g}"
    else:
        text = _clean_text(value)
    if not text:
        return "1.0"
    if "." not in text:
        text = f"{text}.0"
    return text


def _normalise_department(value: Any) -> str:
    raw = _clean_text(value).lower()
    try:
        return DEPARTMENT_ALIASES[raw]
    except KeyError as exc:
        raise ValueError(f"Unknown department: {value!r}") from exc


def _normalise_roles(value: Any, department: str) -> list[str]:
    raw_roles = value if isinstance(value, (list, tuple, set)) else [value]
    roles: set[str] = set()
    for raw in raw_roles:
        text = _clean_text(raw).lower()
        if not text:
            continue
        mapped = ROLE_ALIASES.get(text)
        if mapped is None:
            raise ValueError(f"Unknown role: {raw!r}")
        if mapped == "general":
            roles.update({"admin", "rh", "it", "finance"})
        else:
            roles.add(mapped)
    if not roles:
        raise ValueError("allowed_roles must contain at least one role")
    roles.add("admin")
    ordered = [role for role in ROLE_ORDER if role in roles]
    if not ordered:
        raise ValueError("allowed_roles did not map to a known role")
    return ordered


def _normalise_confidentiality(value: Any) -> str:
    text = _clean_text(value).lower()
    if text in CONFIDENTIALITY_LEVELS:
        return text
    raise ValueError(f"Unknown confidentiality/access value: {value!r}")


def _resolve_pdf_path(entry: dict[str, Any], real_docs_dir: Path) -> Path:
    local_path = entry.get("local_path") or entry.get("filename")
    if not local_path:
        raise ValueError("metadata entry has no local_path/filename")
    path = Path(str(local_path))
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    path = path.resolve()
    root = real_docs_dir.resolve()
    if not path.is_relative_to(root):
        raise ValueError(f"PDF path escapes the real data directory: {path}")
    return path


def _extract_pages(path: Path) -> tuple[list[tuple[int, str]], int, dict[str, str]]:
    try:
        import pymupdf
    except ImportError as exc:  # pragma: no cover - dependency guard
        raise RuntimeError(
            "PyMuPDF is required for real PDF ingestion. "
            "Install it with `pip install pymupdf`."
        ) from exc

    document = pymupdf.open(path)
    try:
        if document.is_encrypted and document.needs_pass:
            raise ValueError("PDF is encrypted and requires a password")
        pages: list[tuple[int, str]] = []
        for page_index in range(document.page_count):
            page = document.load_page(page_index)
            text = _clean_text(page.get_text("text"))
            if text:
                pages.append((page_index + 1, text))
        return pages, int(document.page_count), dict(document.metadata or {})
    finally:
        document.close()


def _fallback_title(pages: list[tuple[int, str]], path: Path) -> str:
    if pages:
        first = pages[0][1]
        candidate = first[:180].strip()
        if candidate and "\ufffd" not in candidate:
            return candidate
    return path.stem.replace("_", " ").strip()


def _clean_title(title: str, pages: list[tuple[int, str]], path: Path) -> str:
    title = _clean_text(title)
    if title and "\ufffd" not in title:
        return title
    return _fallback_title(pages, path)


def _load_entry(entry: dict[str, Any], real_docs_dir: Path) -> PdfDocument:
    path = _resolve_pdf_path(entry, real_docs_dir)
    if not path.exists():
        raise FileNotFoundError(f"missing PDF: {path}")
    if path.suffix.lower() != ".pdf":
        raise ValueError(f"not a PDF: {path}")
    pages, page_count, pdf_metadata = _extract_pages(path)
    if not pages:
        raise ValueError(f"no extractable text in {path.name}")

    department = _normalise_department(entry.get("department"))
    version = _normalise_version(entry.get("version"))
    confidentiality = _normalise_confidentiality(entry.get("access"))
    allowed_roles = _normalise_roles(entry.get("allowed_roles"), department)
    title = _clean_title(
        str(entry.get("title") or pdf_metadata.get("title") or ""), pages, path
    )
    doc_id = _clean_text(entry.get("document_id")) or _slug(path.stem)
    source_url = _clean_text(entry.get("source_url") or entry.get("url"))
    download_date = _clean_text(entry.get("download_date"))
    owner = _clean_text(entry.get("owner") or entry.get("publisher"))

    missing = tuple(
        field_name
        for field_name in DERIVED_FIELDS
        if field_name not in entry or entry.get(field_name) in (None, "", [])
    )
    metadata: dict[str, Any] = {
        "doc_id": doc_id,
        "document_id": doc_id,
        "title": title,
        "department": department,
        "confidentiality": confidentiality,
        "allowed_roles": allowed_roles,
        "version": version,
        "status": "current",
        "date": download_date,
        "owner": owner,
        "tags": entry.get("tags", []),
        "summary": _clean_text(entry.get("summary")),
        "source_url": source_url,
        "file_type": "pdf",
        "source_file": path.name,
        "local_path": path.relative_to(PROJECT_ROOT).as_posix(),
        "page_count": page_count,
    }
    checksum = hashlib.sha256(path.read_bytes()).hexdigest()
    return PdfDocument(
        doc_id=doc_id,
        path=path,
        source_metadata=dict(entry),
        metadata=metadata,
        pages=pages,
        page_count=page_count,
        checksum=checksum,
        missing_fields=missing,
    )


def load_pdf_documents(
    settings: Settings,
    metadata_path: Path | None = None,
) -> PdfLoadResult:
    """Load every PDF listed in ``metadata.json``.

    Missing/unreadable documents are collected in ``errors`` instead of
    aborting the whole corpus.  At least one valid document is required.
    """
    metadata_path = metadata_path or settings.metadata_json
    if not metadata_path.exists():
        raise FileNotFoundError(f"Real metadata file not found: {metadata_path}")
    entries = json.loads(metadata_path.read_text(encoding="utf-8"))
    if not isinstance(entries, list) or not entries:
        raise ValueError(f"{metadata_path} must contain a non-empty JSON list")

    result = PdfLoadResult(discovered=len(entries))
    for index, entry in enumerate(entries):
        label = str(entry.get("filename") or entry.get("local_path") or f"entry-{index}")
        if not isinstance(entry, dict):
            result.errors.append({"file": label, "error": "metadata entry is not an object"})
            continue
        try:
            result.documents.append(_load_entry(entry, settings.real_docs_dir))
        except Exception as exc:
            result.errors.append({"file": label, "error": str(exc)})
    if not result.documents:
        raise RuntimeError(f"No PDF could be loaded from {metadata_path}")
    return result
