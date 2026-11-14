"""Role-Based Access Control (RBAC) for the knowledge assistant.

Security invariant
------------------
The permission filter is translated into a **Chroma ``where`` clause** and is
applied *inside* the vector search.  Documents the user cannot read never enter
the candidate set, so they can never be sent to the LLM.  The prompt is not a
security boundary.

A document is visible when all of the following hold:

1. ``status`` matches the requested status (``current`` by default),
2. its ``department`` is allowed for the user's role,
3. its ``confidentiality`` is at or below the role's maximum level,
4. the user's role is present in the document's ``allowed_roles``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from src.config import Settings, get_settings
from src.permissions.db import get_user_row, log_audit_event
from src.permissions.policy import (
    CONFIDENTIALITY_LEVELS,
    CONFIDENTIALITY_RANK,
    ROLE_POLICY,
    load_roles_policy,
    validate_roles_policy,
)


class UserNotFoundError(LookupError):
    """Raised when a ``user_id`` does not exist in the user store."""


class UnknownRoleError(ValueError):
    """Raised when a user references a role absent from the policy."""


@dataclass(frozen=True)
class UserContext:
    """Resolved identity + effective permissions for one request."""

    user_id: str
    name: str
    role: str
    department: str
    allowed_departments: tuple[str, ...]
    max_confidentiality: str
    allowed_confidentiality: tuple[str, ...]
    can_bypass: bool
    job_title: str = ""
    manager_id: str | None = None
    policy_version: int = 1
    extra: dict[str, Any] = field(default_factory=dict)

    def as_permissions_dict(self) -> dict[str, Any]:
        """Return a JSON-friendly permission description for the UI/MCP."""
        return {
            "user_id": self.user_id,
            "name": self.name,
            "role": self.role,
            "department": self.department,
            "job_title": self.job_title,
            "allowed_departments": list(self.allowed_departments),
            "max_confidentiality": self.max_confidentiality,
            "allowed_confidentiality": list(self.allowed_confidentiality),
            "can_bypass": self.can_bypass,
            "policy_version": self.policy_version,
        }


def _load_policy(settings: Settings) -> dict[str, Any]:
    policy = load_roles_policy(settings.roles_policy_json)
    validate_roles_policy(policy)
    return policy


def get_user(user_id: str, settings: Settings | None = None) -> UserContext:
    """Resolve a user and their effective permissions.

    Raises :class:`UserNotFoundError` for unknown users and
    :class:`UnknownRoleError` if the policy does not define the user's role.
    """
    settings = settings or get_settings()
    row = get_user_row(user_id, settings)
    if row is None:
        raise UserNotFoundError(f"Unknown user_id: {user_id!r}")
    policy = _load_policy(settings)
    role = str(row["role"])
    role_spec = policy["roles"].get(role) or ROLE_POLICY.get(role)
    if role_spec is None:
        raise UnknownRoleError(f"Role {role!r} is not defined in the RBAC policy")
    max_confidentiality = str(role_spec["max_confidentiality"])
    max_rank = CONFIDENTIALITY_RANK[max_confidentiality]
    allowed_confidentiality = tuple(
        level for level in CONFIDENTIALITY_LEVELS if CONFIDENTIALITY_RANK[level] <= max_rank
    )
    return UserContext(
        user_id=str(row["user_id"]),
        name=str(row["name"]),
        role=role,
        department=str(row.get("department") or ""),
        job_title=str(row.get("job_title") or ""),
        manager_id=row.get("manager_id"),
        allowed_departments=tuple(role_spec["allowed_departments"]),
        max_confidentiality=max_confidentiality,
        allowed_confidentiality=allowed_confidentiality,
        can_bypass=bool(role_spec.get("bypass", False)),
        policy_version=int(policy.get("version", 1)),
    )


def get_user_permissions(user_id: str, settings: Settings | None = None) -> dict[str, Any]:
    """Return the effective permissions of a user as a JSON-friendly dict."""
    return get_user(user_id, settings).as_permissions_dict()


def _allowed_roles_from_metadata(metadata: dict[str, Any]) -> set[str]:
    raw = metadata.get("allowed_roles", "")
    if isinstance(raw, str):
        return {role.strip() for role in raw.split(",") if role.strip()}
    if isinstance(raw, (list, tuple, set)):
        return {str(role) for role in raw}
    return set()


def can_access_document(user: UserContext, metadata: dict[str, Any]) -> bool:
    """Check the two-layer ACL against document/chunk metadata."""
    if user.can_bypass:
        return True
    department = str(metadata.get("department", ""))
    confidentiality = str(metadata.get("confidentiality", ""))
    if department not in user.allowed_departments:
        return False
    if confidentiality not in user.allowed_confidentiality:
        return False
    allowed_roles = _allowed_roles_from_metadata(metadata)
    return user.role in allowed_roles


def build_chroma_filter(
    user: UserContext,
    *,
    status: str = "current",
    doc_ids: list[str] | None = None,
    version: str | None = None,
) -> dict[str, Any]:
    """Translate permissions into a Chroma ``where`` clause.

    The filter includes the per-role ACL boolean (``acl_<role>``) which is
    stored on every chunk at ingestion time.  This avoids relying on Chroma's
    handling of list-valued metadata.
    """
    conditions: list[dict[str, Any]] = []
    if status != "all":
        conditions.append({"status": status})
    if not user.can_bypass:
        conditions.append({"department": {"$in": list(user.allowed_departments)}})
        conditions.append({"confidentiality": {"$in": list(user.allowed_confidentiality)}})
        conditions.append({f"acl_{user.role}": True})
    else:
        # Admin still only sees roles that exist in the ACL, which is all of them.
        conditions.append({f"acl_{user.role}": True})
    if doc_ids:
        conditions.append({"doc_id": {"$in": list(doc_ids)}})
    if version:
        conditions.append({"version": version})
    if len(conditions) == 1:
        return conditions[0]
    return {"$and": conditions}


def resolve_status_filter(
    requested_status: str | None,
    explicit_version: str | None,
    settings: Settings | None = None,
) -> str:
    """Return the status filter to use.

    By default only current documents are returned.  An explicit version query
    (e.g. ``"version 1.0"``) or an explicit status argument may target
    superseded versions, but the permission filter still applies.
    """
    settings = settings or get_settings()
    if requested_status:
        if requested_status not in {"current", "superseded", "all"}:
            raise ValueError("status must be one of: current, superseded, all")
        return requested_status
    if explicit_version:
        return "all"
    return settings.default_status


def require_access(user: UserContext, metadata: dict[str, Any], *, action: str = "access") -> bool:
    """Check access and append an audit event."""
    allowed = can_access_document(user, metadata)
    log_audit_event(
        user_id=user.user_id,
        action=action,
        detail=str(metadata.get("doc_id", "")),
        allowed=allowed,
        metadata={"department": metadata.get("department"), "role": user.role},
    )
    return allowed
