from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, status

from src.api import auth, storage
from src.api.schemas import UserCreateRequest, UserUpdateRequest
from src.config import get_settings
from src.permissions.db import log_audit_event
from src.permissions.policy import DEPARTMENTS, ROLES
from src.permissions.rbac import UserContext

router = APIRouter(prefix="/users", tags=["users"])


def _rows() -> list[dict[str, Any]]:
    settings = get_settings()
    rows = []
    for record in storage.read_users_json(settings):
        user_id = str(record.get("user_id") or "")
        rows.append(
            {
                "id": user_id,
                "name": str(record.get("name") or ""),
                "email": str(record.get("email") or ""),
                "role": str(record.get("role") or ""),
                "department": str(record.get("department") or ""),
                "job_title": str(record.get("job_title") or ""),
                "created_at": str(record.get("created_at") or ""),
                "is_active": storage.is_active_user(user_id, settings),
            }
        )
    return rows


def _next_id(rows: list[dict[str, Any]]) -> str:
    numbers = [int(row["id"][1:]) for row in rows if row["id"].startswith("u") and row["id"][1:].isdigit()]
    return f"u{max(numbers, default=0) + 1:03d}"


def _validate_role_department(role: str | None, department: str | None) -> None:
    if role is not None and role not in ROLES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Rôle invalide")
    if department is not None and department not in DEPARTMENTS:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Département invalide")


@router.get("")
def users(user: UserContext = Depends(auth.require_capability("manage_users"))) -> dict[str, Any]:
    rows = _rows()
    return {"users": rows, "roles": ROLES, "departments": DEPARTMENTS}


@router.post("", status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreateRequest,
    request: Request,
    user: UserContext = Depends(auth.require_capability("manage_users")),
) -> dict[str, Any]:
    settings = get_settings()
    _validate_role_department(payload.role, payload.department)
    records = storage.read_users_json(settings)
    if any(str(item.get("email") or "").lower() == payload.email.lower() for item in records):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Cet email est déjà utilisé")
    from datetime import UTC, datetime

    from src.api.auth import hash_password

    user_id = _next_id(_rows())
    record = {
        "user_id": user_id,
        "name": payload.name.strip(),
        "email": payload.email,
        "role": payload.role,
        "department": payload.department,
        "job_title": payload.job_title.strip(),
        "manager_id": None,
        "created_at": datetime.now(UTC).date().isoformat(),
    }
    records.append(record)
    storage.write_users_json(records, settings)
    storage.set_password_hash(user_id, hash_password(auth.demo_password()), settings)
    log_audit_event(
        user_id=user.user_id,
        action="user_created",
        detail=user_id,
        allowed=True,
        metadata={"ip": auth.client_ip(request)},
        settings=settings,
    )
    return next(row for row in _rows() if row["id"] == user_id)


@router.put("/{user_id}")
def update_user(
    user_id: str,
    payload: UserUpdateRequest,
    request: Request,
    user: UserContext = Depends(auth.require_capability("manage_users")),
) -> dict[str, Any]:
    settings = get_settings()
    values = payload.model_dump(exclude_none=True)
    _validate_role_department(values.get("role"), values.get("department"))
    records = storage.read_users_json(settings)
    record = next((item for item in records if str(item.get("user_id")) == user_id), None)
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Utilisateur introuvable")
    if values.get("role") == "employe" and record.get("role") == "admin":
        admins = [item for item in records if item.get("role") == "admin"]
        if len(admins) == 1:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Dernier administrateur conservé")
    if "email" in values:
        if any(
            str(item.get("email") or "").lower() == values["email"].lower()
            for item in records
            if str(item.get("user_id")) != user_id
        ):
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Cet email est déjà utilisé")
    mapping = {
        "name": "name",
        "email": "email",
        "role": "role",
        "department": "department",
        "job_title": "job_title",
    }
    for source, target in mapping.items():
        if source in values:
            record[target] = str(values[source]).strip()
    storage.write_users_json(records, settings)
    if "is_active" in values:
        if not values["is_active"] and user_id == user.user_id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Impossible de désactiver son propre compte")
        storage.set_user_active(user_id, bool(values["is_active"]), settings)
        if not values["is_active"]:
            from src.api.storage import delete_sessions_for_user

            delete_sessions_for_user(user_id, settings)
    log_audit_event(
        user_id=user.user_id,
        action="user_updated",
        detail=user_id,
        allowed=True,
        metadata={"ip": auth.client_ip(request)},
        settings=settings,
    )
    return next(row for row in _rows() if row["id"] == user_id)


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(
    user_id: str,
    request: Request,
    user: UserContext = Depends(auth.require_capability("manage_users")),
) -> None:
    settings = get_settings()
    if user_id == user.user_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Impossible de supprimer son propre compte")
    records = storage.read_users_json(settings)
    remaining = [item for item in records if str(item.get("user_id")) != user_id]
    if len(remaining) == len(records):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Utilisateur introuvable")
    if not any(item.get("role") == "admin" for item in remaining):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Dernier administrateur conservé")
    storage.write_users_json(remaining, settings)
    storage.remove_user(user_id, settings)
    log_audit_event(
        user_id=user.user_id,
        action="user_deleted",
        detail=user_id,
        allowed=True,
        metadata={"ip": auth.client_ip(request)},
        settings=settings,
    )
