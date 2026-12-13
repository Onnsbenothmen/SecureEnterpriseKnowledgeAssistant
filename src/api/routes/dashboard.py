from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Depends

from src.api import auth, catalog, storage
from src.api.capabilities import capabilities_for
from src.config import get_settings
from src.permissions.db import list_users, recent_audit_events
from src.permissions.rbac import UserContext

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


def _activity(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    labels = {
        "login": "Connexion",
        "logout": "Déconnexion",
        "search_documents": "Recherche documentaire",
        "question_asked": "Question posée",
        "document_uploaded": "Document importé",
        "document_viewed": "Document consulté",
        "document_updated": "Document modifié",
        "document_deleted": "Document supprimé",
        "access_denied": "Accès refusé",
        "permission_updated": "Permission modifiée",
        "user_created": "Utilisateur créé",
        "user_updated": "Utilisateur modifié",
        "user_deleted": "Utilisateur supprimé",
    }
    return [
        {
            "id": event["id"],
            "created_at": event["created_at"],
            "user_id": event["user_id"],
            "action": event["action"],
            "label": labels.get(str(event["action"]), str(event["action"])),
            "detail": event["detail"],
            "allowed": bool(event["allowed"]),
        }
        for event in events[:8]
    ]


@router.get("")
def dashboard(user: UserContext = Depends(auth.current_user)) -> dict[str, Any]:
    settings = get_settings()
    records = catalog.visible_records(user, settings)
    total_documents = len(catalog.all_records(settings))
    events = recent_audit_events(limit=200, settings=settings)
    usage = storage.audit_usage(7, settings)
    users = [item for item in list_users(settings) if item.get("is_active", 1)]
    return {
        "stats": {
            "documents_total": total_documents,
            "documents_accessible": len(records),
            "users": len(users),
            "questions": storage.audit_count("question_asked", settings),
        },
        "activity": _activity(events),
        "recent_documents": records[:5],
        "usage": usage,
        "capabilities": capabilities_for(user.role, settings),
        "generated_at": datetime.now(UTC).isoformat(),
    }
