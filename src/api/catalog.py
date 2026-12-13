from __future__ import annotations

import hashlib
import json
import re
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from fastapi import HTTPException, UploadFile, status

from src.config import PROJECT_ROOT, Settings, get_settings
from src.ingestion.embeddings import get_embedder
from src.ingestion.pdf_chunking import ROLE_NAMES, chunk_pdf_document
from src.ingestion.pdf_load import PdfDocument, _extract_pages
from src.ingestion.store import VectorStore, validate_embedder_matches_index
from src.permissions.policy import CONFIDENTIALITY_LEVELS, DEPARTMENTS
from src.permissions.rbac import UserContext, can_access_document

MAX_UPLOAD_BYTES = 25 * 1024 * 1024
_SLUG_RE = re.compile(r"[^a-z0-9]+")


def _slug(value: str) -> str:
    return _SLUG_RE.sub("-", value.lower()).strip("-") or "document"


def _roles(value: Any) -> list[str]:
    if isinstance(value, str):
        return [item.strip() for item in value.split(",") if item.strip()]
    if isinstance(value, (list, tuple, set)):
        return [str(item) for item in value]
    return []


def _manifest(settings: Settings) -> dict[str, Any]:
    path = Path(settings.index_manifest_path)
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _write_manifest(manifest: dict[str, Any], settings: Settings) -> None:
    Path(settings.index_manifest_path).write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def _size_bytes(metadata: dict[str, Any]) -> int:
    raw = str(metadata.get("local_path") or "")
    if not raw:
        return 0
    path = Path(raw)
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    try:
        return int(path.stat().st_size) if path.is_file() else 0
    except OSError:
        return 0


def _record(doc_id: str, hits: list[Any], checksum: str = "") -> dict[str, Any]:
    metadata = dict(hits[0].metadata)
    return {
        "id": doc_id,
        "title": str(metadata.get("title") or doc_id),
        "category": str(metadata.get("category") or "Général"),
        "department": str(metadata.get("department") or ""),
        "date": str(metadata.get("date") or ""),
        "file_type": str(metadata.get("file_type") or "pdf"),
        "confidentiality": str(metadata.get("confidentiality") or ""),
        "allowed_roles": _roles(metadata.get("allowed_roles")),
        "chunks": len(hits),
        "pages": int(metadata.get("page_count") or 0),
        "status": str(metadata.get("status") or ""),
        "version": str(metadata.get("version") or "1.0"),
        "source_file": str(metadata.get("source_file") or ""),
        "local_path": str(metadata.get("local_path") or ""),
        "checksum": checksum,
        "size_bytes": _size_bytes(metadata),
        "owner": str(metadata.get("owner") or ""),
        "tags": _roles(metadata.get("tags")),
        "preview_available": bool(_size_bytes(metadata)),
    }


def all_records(settings: Settings | None = None) -> list[dict[str, Any]]:
    settings = settings or get_settings()
    manifest = _manifest(settings)
    checksums = {
        str(item.get("doc_id")): str(item.get("checksum_sha256") or "")
        for item in manifest.get("documents", [])
    }
    store = VectorStore(settings)
    result = store.collection().get(include=["metadatas"], limit=20000)
    grouped: dict[str, list[Any]] = {}
    for _chunk_id, metadata in zip(
        result.get("ids", []), result.get("metadatas", []), strict=False
    ):
        metadata = dict(metadata or {})
        doc_id = str(metadata.get("doc_id") or "")
        if not doc_id:
            continue
        grouped.setdefault(doc_id, []).append(type("Hit", (), {"metadata": metadata})())
    return [_record(doc_id, hits, checksums.get(doc_id, "")) for doc_id, hits in grouped.items()]


def visible_records(user: UserContext, settings: Settings | None = None) -> list[dict[str, Any]]:
    settings = settings or get_settings()
    store = VectorStore(settings)
    result = store.collection().get(include=["metadatas"], limit=20000)
    allowed: dict[str, list[dict[str, Any]]] = {}
    for metadata in result.get("metadatas", []):
        metadata = dict(metadata or {})
        doc_id = str(metadata.get("doc_id") or "")
        if not doc_id or not can_access_document(user, metadata):
            continue
        allowed.setdefault(doc_id, []).append(metadata)
    records = []
    checksums = {
        str(item.get("doc_id")): str(item.get("checksum_sha256") or "")
        for item in _manifest(settings).get("documents", [])
    }
    for doc_id, metadatas in allowed.items():
        hits = [type("Hit", (), {"metadata": item})() for item in metadatas]
        records.append(_record(doc_id, hits, checksums.get(doc_id, "")))
    return sorted(records, key=lambda item: (item["date"], item["title"]), reverse=True)


def document_detail(
    doc_id: str, user: UserContext, settings: Settings | None = None
) -> dict[str, Any] | None:
    settings = settings or get_settings()
    store = VectorStore(settings)
    hits = store.get_by_doc_id(doc_id, limit=20000)
    authorized = [hit for hit in hits if can_access_document(user, hit.metadata)]
    if not authorized:
        return None
    records = {item["id"]: item for item in visible_records(user, settings)}
    detail = dict(records.get(doc_id) or _record(doc_id, authorized))
    detail["chunks"] = len(authorized)
    detail["sections"] = sorted({str(hit.metadata.get("section") or "") for hit in authorized} - {""})
    detail["status"] = str(authorized[0].metadata.get("status") or "")
    detail["version"] = str(authorized[0].metadata.get("version") or "1.0")
    return detail


def _normalise_roles(values: list[str]) -> list[str]:
    roles = [str(value).strip().lower() for value in values if str(value).strip()]
    roles = [role for role in roles if role in ROLE_NAMES]
    if "admin" not in roles:
        roles.append("admin")
    return [role for role in ROLE_NAMES if role in roles]


def update_document(
    doc_id: str,
    payload: dict[str, Any],
    user: UserContext,
    settings: Settings | None = None,
) -> dict[str, Any]:
    settings = settings or get_settings()
    detail = document_detail(doc_id, user, settings)
    if detail is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document introuvable ou non autorisé")
    department = str(payload.get("department") or detail["department"]).strip().lower()
    if department not in DEPARTMENTS:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Département invalide")
    confidentiality = str(payload.get("confidentiality") or detail["confidentiality"]).strip().lower()
    if confidentiality not in CONFIDENTIALITY_LEVELS:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Classification invalide")
    roles = _normalise_roles(payload.get("allowed_roles") or detail["allowed_roles"])
    store = VectorStore(settings)
    hits = store.get_by_doc_id(doc_id, limit=20000)
    collection = store.collection()
    ids: list[str] = []
    metadatas: list[dict[str, Any]] = []
    for hit in hits:
        metadata = dict(hit.metadata)
        metadata.update(
            {
                "title": str(payload.get("title") or metadata.get("title") or ""),
                "category": str(payload.get("category") or metadata.get("category") or "Général"),
                "department": department,
                "confidentiality": confidentiality,
                "allowed_roles": ",".join(roles),
            }
        )
        for role in ROLE_NAMES:
            metadata[f"acl_{role}"] = role in roles
        ids.append(hit.chunk_id)
        metadatas.append(metadata)
    if ids:
        collection.update(ids=ids, metadatas=metadatas)
    path = Path(settings.metadata_json)
    entries = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    for entry in entries:
        if str(entry.get("document_id") or "") == doc_id or str(entry.get("doc_id") or "") == doc_id:
            entry["title"] = str(payload.get("title") or entry.get("title") or "")
            entry["category"] = str(payload.get("category") or entry.get("category") or "Général")
            entry["department"] = department
            entry["access"] = confidentiality
            entry["confidentiality"] = confidentiality
            entry["allowed_roles"] = roles
    path.write_text(json.dumps(entries, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return document_detail(doc_id, user, settings) or detail


def delete_document(doc_id: str, user: UserContext, settings: Settings | None = None) -> None:
    settings = settings or get_settings()
    detail = document_detail(doc_id, user, settings)
    if detail is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document introuvable ou non autorisé")
    store = VectorStore(settings)
    store.collection().delete(where={"doc_id": doc_id})
    if detail["local_path"]:
        source = Path(detail["local_path"])
        if not source.is_absolute():
            source = PROJECT_ROOT / source
        if source.is_file():
            trash = Path(settings.data_dir) / "trash"
            trash.mkdir(parents=True, exist_ok=True)
            target = trash / f"{_slug(doc_id)}-{uuid.uuid4().hex[:6]}.pdf"
            source.rename(target)
    path = Path(settings.metadata_json)
    if path.exists():
        entries = json.loads(path.read_text(encoding="utf-8"))
        remaining = [
            entry
            for entry in entries
            if str(entry.get("document_id") or "") != doc_id and str(entry.get("doc_id") or "") != doc_id
        ]
        path.write_text(json.dumps(remaining, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    manifest = _manifest(settings)
    manifest["documents"] = [
        item for item in manifest.get("documents", []) if str(item.get("doc_id")) != doc_id
    ]
    manifest["logical_documents"] = len(manifest["documents"])
    manifest["chunks"] = max(0, int(manifest.get("chunks", 0)) - int(detail["chunks"]))
    _write_manifest(manifest, settings)


async def upload_document(
    upload: UploadFile,
    fields: dict[str, Any],
    user: UserContext,
    settings: Settings | None = None,
) -> dict[str, Any]:
    settings = settings or get_settings()
    raw = await upload.read(MAX_UPLOAD_BYTES + 1)
    if len(raw) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="Fichier trop volumineux (25 Mo maximum)")
    if not raw.startswith(b"%PDF-"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Seuls les fichiers PDF sont acceptés")
    title = str(fields.get("title") or upload.filename or "Document").strip()[:200]
    department = str(fields.get("department") or "").strip().lower()
    if department not in DEPARTMENTS:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Département invalide")
    confidentiality = str(fields.get("confidentiality") or "internal").strip().lower()
    if confidentiality not in CONFIDENTIALITY_LEVELS:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Classification invalide")
    roles = _normalise_roles(fields.get("allowed_roles") or [])
    doc_id = f"{_slug(title)}-{uuid.uuid4().hex[:8]}"
    uploads_dir = Path(settings.real_docs_dir) / "uploads"
    uploads_dir.mkdir(parents=True, exist_ok=True)
    safe_name = f"{doc_id}.pdf"
    target = uploads_dir / safe_name
    target.write_bytes(raw)
    try:
        pages, page_count, _ = _extract_pages(target)
        if not pages:
            raise ValueError("Aucun texte extractible dans ce PDF")
        today = datetime.now(UTC).date().isoformat()
        metadata: dict[str, Any] = {
            "doc_id": doc_id,
            "document_id": doc_id,
            "title": title,
            "category": str(fields.get("category") or "Général").strip()[:100],
            "department": department,
            "confidentiality": confidentiality,
            "access": confidentiality,
            "allowed_roles": roles,
            "version": "1.0",
            "status": "current",
            "date": today,
            "owner": user.name,
            "tags": [],
            "source_url": "",
            "file_type": "pdf",
            "source_file": safe_name,
            "local_path": target.relative_to(PROJECT_ROOT).as_posix(),
            "page_count": page_count,
        }
        document = PdfDocument(
            doc_id=doc_id,
            path=target,
            source_metadata=dict(metadata),
            metadata=metadata,
            pages=pages,
            page_count=page_count,
            checksum=hashlib.sha256(raw).hexdigest(),
        )
        chunks = chunk_pdf_document(document, settings.chunk_size_chars, settings.chunk_overlap_chars)
        embedder = get_embedder(settings)
        validate_embedder_matches_index(settings, embedder)
        store = VectorStore(settings)
        vectors = embedder.embed_documents([chunk.embedding_text for chunk in chunks])
        store.add_chunks(chunks, vectors)
    except Exception:
        target.unlink(missing_ok=True)
        raise
    entry = dict(metadata)
    entry["filename"] = f"uploads/{safe_name}"
    entry["format"] = "pdf"
    path = Path(settings.metadata_json)
    entries = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    entries.append(entry)
    path.write_text(json.dumps(entries, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    manifest = _manifest(settings)
    manifest["document_files"] = int(manifest.get("document_files", 0)) + 1
    manifest["logical_documents"] = int(manifest.get("logical_documents", 0)) + 1
    manifest["pages"] = int(manifest.get("pages", 0)) + page_count
    manifest["chunks"] = int(manifest.get("chunks", 0)) + len(chunks)
    manifest.setdefault("documents", []).append(
        {
            "doc_id": doc_id,
            "source_file": safe_name,
            "title": title,
            "department": department,
            "version": "1.0",
            "pages": page_count,
            "checksum_sha256": document.checksum,
        }
    )
    _write_manifest(manifest, settings)
    return {
        "id": doc_id,
        "title": title,
        "chunks": len(chunks),
        "pages": page_count,
        "status": "indexed",
    }
