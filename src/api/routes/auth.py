from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status

from src.api import auth, capabilities, storage
from src.api.schemas import LoginRequest
from src.config import get_settings
from src.permissions.db import log_audit_event
from src.permissions.rbac import UserContext, get_user

router = APIRouter(prefix="/auth", tags=["authentication"])


def _user_payload(user: UserContext) -> dict[str, object]:
    email = ""
    for record in storage.read_users_json():
        if str(record.get("user_id")) == user.user_id:
            email = str(record.get("email") or "")
            break
    return {
        "id": user.user_id,
        "name": user.name,
        "email": email,
        "role": user.role,
        "department": user.department,
        "job_title": user.job_title,
    }


@router.post("/login")
def login(payload: LoginRequest, request: Request, response: Response) -> dict[str, object]:
    settings = get_settings()
    user_id = auth.authenticate(payload.email, payload.password, settings)
    ip = auth.client_ip(request)
    if user_id is None:
        log_audit_event(
            user_id=payload.email[:120],
            action="login",
            detail="Échec d'authentification",
            allowed=False,
            metadata={"ip": ip},
            settings=settings,
        )
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Email ou mot de passe incorrect")
    user = get_user(user_id, settings)
    auth.set_session(response, user_id, settings)
    log_audit_event(
        user_id=user_id,
        action="login",
        detail="Connexion réussie",
        allowed=True,
        metadata={"ip": ip},
        settings=settings,
    )
    return {
        "user": _user_payload(user),
        "permissions": user.as_permissions_dict(),
        "capabilities": capabilities.capabilities_for(user.role, settings),
    }


@router.post("/logout")
def logout(request: Request, response: Response, user: UserContext = Depends(auth.current_user)) -> dict[str, str]:
    auth.clear_session(request, response)
    log_audit_event(
        user_id=user.user_id,
        action="logout",
        detail="Déconnexion",
        allowed=True,
        metadata={"ip": auth.client_ip(request)},
    )
    return {"message": "Déconnecté"}


@router.get("/me")
def me(user: UserContext = Depends(auth.current_user)) -> dict[str, object]:
    settings = get_settings()
    return {
        "user": _user_payload(user),
        "permissions": user.as_permissions_dict(),
        "capabilities": capabilities.capabilities_for(user.role, settings),
    }
