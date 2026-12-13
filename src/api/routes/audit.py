from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Depends, Query

from src.api import auth
from src.config import get_settings
from src.permissions.db import recent_audit_events
from src.permissions.rbac import UserContext

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("")
def audit_logs(
    user_id: str = Query(default=""),
    action: str = Query(default=""),
    outcome: str = Query(default=""),
    date_from: str = Query(default=""),
    date_to: str = Query(default=""),
    limit: int = Query(default=300, ge=1, le=2000),
    user: UserContext = Depends(auth.require_admin),
) -> dict[str, Any]:
    settings = get_settings()
    events = recent_audit_events(limit=limit, settings=settings)
    rows: list[dict[str, Any]] = []
    for event in events:
        raw_metadata = event.get("metadata") or "{}"
        try:
            metadata = json.loads(raw_metadata) if isinstance(raw_metadata, str) else dict(raw_metadata)
        except (ValueError, TypeError):
            metadata = {}
        created = str(event.get("created_at") or "")
        if user_id and user_id not in str(event.get("user_id") or ""):
            continue
        if action and action not in str(event.get("action") or ""):
            continue
        if outcome == "allowed" and not event.get("allowed"):
            continue
        if outcome == "denied" and event.get("allowed"):
            continue
        if date_from and created[:10] < date_from:
            continue
        if date_to and created[:10] > date_to:
            continue
        rows.append(
            {
                "id": event.get("id"),
                "created_at": created,
                "user_id": str(event.get("user_id") or ""),
                "action": str(event.get("action") or ""),
                "document": str(event.get("detail") or ""),
                "allowed": bool(event.get("allowed")),
                "metadata": metadata,
                "ip": str(metadata.get("ip") or ""),
            }
        )
    return {
        "events": rows,
        "total": len(rows),
        "actions": sorted({str(item.get("action") or "") for item in events}),
        "users": sorted({str(item.get("user_id") or "") for item in events}),
    }
