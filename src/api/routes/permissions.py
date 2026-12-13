from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from src.api import auth, capabilities
from src.api.schemas import CapabilitiesRequest
from src.config import get_settings
from src.permissions.db import log_audit_event
from src.permissions.rbac import UserContext

router = APIRouter(prefix="/permissions", tags=["permissions"])


@router.get("/roles")
def roles(user: UserContext = Depends(auth.current_user)) -> dict[str, object]:
    settings = get_settings()
    return {
        "roles": capabilities.role_matrix(settings),
        "capabilities": list(capabilities.CAPABILITIES),
        "can_manage": capabilities.capabilities_for(user.role, settings).get("manage_permissions", False),
    }


@router.put("/roles/{role}")
def update_role(
    role: str,
    payload: CapabilitiesRequest,
    request: Request,
    user: UserContext = Depends(auth.require_capability("manage_permissions")),
) -> dict[str, object]:
    settings = get_settings()
    rows = capabilities.update_capabilities(role, payload.capabilities, settings)
    log_audit_event(
        user_id=user.user_id,
        action="permission_updated",
        detail=role,
        allowed=True,
        metadata={"ip": auth.client_ip(request), "capabilities": payload.capabilities},
        settings=settings,
    )
    return {"roles": rows, "can_manage": True}
