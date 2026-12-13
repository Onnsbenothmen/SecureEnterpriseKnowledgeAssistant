from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    Request,
    Response,
    UploadFile,
    status,
)
from fastapi.responses import FileResponse

from src.api import auth, catalog
from src.api.schemas import DocumentUpdateRequest
from src.config import PROJECT_ROOT, get_settings
from src.permissions.db import log_audit_event
from src.permissions.rbac import UserContext

router = APIRouter(prefix="/documents", tags=["documents"])


def _accessible(doc_id: str, user: UserContext) -> dict[str, Any]:
    detail = catalog.document_detail(doc_id, user)
    if detail is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document introuvable ou non autorisé")
    return detail


def _pdf_path(record: dict[str, Any]) -> Path:
    settings = get_settings()
    raw = str(record.get("local_path") or "")
    if not raw:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Fichier indisponible")
    path = Path(raw)
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    path = path.resolve()
    if not path.is_relative_to(Path(settings.real_docs_dir).resolve()):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Chemin de fichier invalide")
    if not path.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Fichier introuvable")
    return path


@router.get("")
def documents(
    q: str = Query(default=""),
    category: str = Query(default=""),
    department: str = Query(default=""),
    user: UserContext = Depends(auth.current_user),
) -> list[dict[str, Any]]:
    records = catalog.visible_records(user)
    needle = q.strip().lower()
    return [
        record
        for record in records
        if (not needle or needle in f"{record['title']} {record['category']} {record['source_file']}".lower())
        and (not category or record["category"] == category)
        and (not department or record["department"] == department)
    ]


@router.get("/{doc_id}")
def document_details(doc_id: str, user: UserContext = Depends(auth.current_user)) -> dict[str, Any]:
    detail = _accessible(doc_id, user)
    log_audit_event(
        user_id=user.user_id,
        action="document_viewed",
        detail=doc_id,
        allowed=True,
        metadata={"ip": ""},
    )
    return detail


@router.get("/{doc_id}/preview")
def preview(doc_id: str, user: UserContext = Depends(auth.current_user)) -> FileResponse:
    record = _accessible(doc_id, user)
    return FileResponse(_pdf_path(record), media_type="application/pdf")


@router.get("/{doc_id}/download")
def download(
    doc_id: str,
    request: Request,
    user: UserContext = Depends(auth.current_user),
) -> FileResponse:
    record = _accessible(doc_id, user)
    log_audit_event(
        user_id=user.user_id,
        action="document_downloaded",
        detail=doc_id,
        allowed=True,
        metadata={"ip": auth.client_ip(request)},
    )
    return FileResponse(
        _pdf_path(record),
        media_type="application/pdf",
        filename=record.get("source_file") or f"{doc_id}.pdf",
    )


@router.put("/{doc_id}")
def update_document(
    doc_id: str,
    payload: DocumentUpdateRequest,
    request: Request,
    user: UserContext = Depends(auth.require_capability("update")),
) -> dict[str, Any]:
    updated = catalog.update_document(doc_id, payload.model_dump(exclude_none=True), user)
    log_audit_event(
        user_id=user.user_id,
        action="document_updated",
        detail=doc_id,
        allowed=True,
        metadata={"ip": auth.client_ip(request)},
    )
    return updated


@router.delete("/{doc_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    doc_id: str,
    request: Request,
    user: UserContext = Depends(auth.require_capability("delete")),
) -> Response:
    catalog.delete_document(doc_id, user)
    log_audit_event(
        user_id=user.user_id,
        action="document_deleted",
        detail=doc_id,
        allowed=True,
        metadata={"ip": auth.client_ip(request)},
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_document(
    request: Request,
    file: UploadFile = File(...),
    title: str = Form(default=""),
    category: str = Form(default="Général"),
    department: str = Form(...),
    confidentiality: str = Form(default="internal"),
    allowed_roles: list[str] = Form(default=[]),
    user: UserContext = Depends(auth.require_capability("upload")),
) -> dict[str, Any]:
    result = await catalog.upload_document(
        file,
        {
            "title": title,
            "category": category,
            "department": department,
            "confidentiality": confidentiality,
            "allowed_roles": allowed_roles,
        },
        user,
    )
    log_audit_event(
        user_id=user.user_id,
        action="document_uploaded",
        detail=result["id"],
        allowed=True,
        metadata={
            "chunks": result["chunks"],
            "department": department,
            "ip": auth.client_ip(request),
        },
    )
    return result


@router.get("/meta/filters")
def filters(user: UserContext = Depends(auth.current_user)) -> dict[str, list[str]]:
    records = catalog.visible_records(user)
    return {
        "categories": sorted({record["category"] for record in records}),
        "departments": sorted({record["department"] for record in records}),
        "confidentiality": sorted({record["confidentiality"] for record in records}),
        "roles": sorted({role for record in records for role in record["allowed_roles"]}),
    }
