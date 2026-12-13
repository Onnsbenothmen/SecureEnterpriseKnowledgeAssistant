from __future__ import annotations

import hashlib
import hmac
import os
import secrets

from fastapi import Depends, HTTPException, Request, Response, status

from src.api import capabilities, storage
from src.config import Settings, get_settings
from src.permissions.rbac import UserContext, get_user

COOKIE_NAME = "seka_session"
SESSION_TTL_HOURS = 8
_PBKDF2_ITERATIONS = 210000
_DUMMY_HASH = hashlib.pbkdf2_hmac("sha256", b"invalid", b"0" * 16, 1000).hex()


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, _PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${_PBKDF2_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, encoded: str | None) -> bool:
    if not encoded:
        hmac.compare_digest(_DUMMY_HASH, _DUMMY_HASH)
        return False
    try:
        algorithm, iterations, salt_hex, digest_hex = encoded.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), int(iterations)
        )
        return hmac.compare_digest(digest.hex(), digest_hex)
    except (ValueError, TypeError):
        return False


def demo_password() -> str:
    return os.getenv("SEKA_DEMO_PASSWORD", "Demo@2026!")


def ensure_demo_accounts(settings: Settings | None = None) -> None:
    settings = settings or get_settings()
    storage.migrate(settings)
    password_hash = hash_password(demo_password())
    for record in storage.read_users_json(settings):
        user_id = str(record.get("user_id") or "")
        if user_id and not storage.get_password_hash(user_id, settings):
            storage.set_password_hash(user_id, password_hash, settings)


def authenticate(email: str, password: str, settings: Settings | None = None) -> str | None:
    settings = settings or get_settings()
    normalized = email.strip().lower()
    matched: str | None = None
    for record in storage.read_users_json(settings):
        if str(record.get("email") or "").strip().lower() == normalized:
            matched = str(record["user_id"])
            break
    if matched is None:
        verify_password(password, None)
        return None
    stored = storage.get_password_hash(matched, settings)
    if not verify_password(password, stored) or not storage.is_active_user(matched, settings):
        return None
    return matched


def set_session(response: Response, user_id: str, settings: Settings | None = None) -> None:
    settings = settings or get_settings()
    token = storage.create_session(user_id, settings, SESSION_TTL_HOURS)
    response.set_cookie(
        COOKIE_NAME,
        token,
        max_age=SESSION_TTL_HOURS * 3600,
        httponly=True,
        samesite="lax",
        secure=settings.app_env == "prod",
        path="/",
    )


def clear_session(request: Request, response: Response, settings: Settings | None = None) -> None:
    token = request.cookies.get(COOKIE_NAME)
    if token:
        storage.delete_session(token, settings)
    response.delete_cookie(COOKIE_NAME, path="/", samesite="lax")


async def current_user(request: Request) -> UserContext:
    settings = get_settings()
    token = request.cookies.get(COOKIE_NAME)
    user_id = storage.session_user_id(token, settings) if token else None
    if not user_id or not storage.is_active_user(user_id, settings):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expirée ou absente")
    try:
        return get_user(user_id, settings)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Utilisateur invalide") from exc


async def require_admin(user: UserContext = Depends(current_user)) -> UserContext:
    if user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Accès réservé aux administrateurs")
    return user


def require_capability(name: str):
    async def dependency(user: UserContext = Depends(current_user)) -> UserContext:
        if not capabilities.capabilities_for(user.role).get(name, False):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Vous n'avez pas l'autorisation nécessaire",
            )
        return user

    return dependency


def client_ip(request: Request) -> str:
    return request.client.host if request.client else ""
