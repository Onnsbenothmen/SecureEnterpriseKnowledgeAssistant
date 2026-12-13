from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import HTTPException, status

from src.config import Settings, get_settings
from src.permissions.policy import ROLES

CAPABILITIES = ("read", "upload", "update", "delete", "manage_users", "manage_permissions")

DEFAULT_CAPABILITIES: dict[str, dict[str, bool]] = {
    "employe": {"read": True, "upload": False, "update": False, "delete": False, "manage_users": False, "manage_permissions": False},
    "manager": {"read": True, "upload": True, "update": True, "delete": False, "manage_users": False, "manage_permissions": False},
    "rh": {"read": True, "upload": True, "update": True, "delete": False, "manage_users": False, "manage_permissions": False},
    "finance": {"read": True, "upload": True, "update": True, "delete": False, "manage_users": False, "manage_permissions": False},
    "it": {"read": True, "upload": True, "update": True, "delete": False, "manage_users": False, "manage_permissions": False},
    "admin": {"read": True, "upload": True, "update": True, "delete": True, "manage_users": True, "manage_permissions": True},
}

ROLE_LABELS = {
    "admin": "Administrateur",
    "rh": "RH",
    "it": "IT",
    "finance": "Finance",
    "employe": "Employé",
    "manager": "Manager",
}


def load_policy(settings: Settings | None = None) -> dict[str, Any]:
    settings = settings or get_settings()
    path = Path(settings.roles_policy_json)
    return json.loads(path.read_text(encoding="utf-8"))


def save_policy(policy: dict[str, Any], settings: Settings | None = None) -> None:
    settings = settings or get_settings()
    path = Path(settings.roles_policy_json)
    path.write_text(json.dumps(policy, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def capabilities_for(role: str, settings: Settings | None = None) -> dict[str, bool]:
    policy = load_policy(settings)
    stored = policy.get("roles", {}).get(role, {}).get("capabilities")
    defaults = DEFAULT_CAPABILITIES.get(role, {name: False for name in CAPABILITIES})
    if not isinstance(stored, dict):
        return dict(defaults)
    return {name: bool(stored.get(name, defaults.get(name, False))) for name in CAPABILITIES}


def role_matrix(settings: Settings | None = None) -> list[dict[str, Any]]:
    policy = load_policy(settings)
    rows: list[dict[str, Any]] = []
    for role in ROLES:
        spec = policy.get("roles", {}).get(role, {})
        rows.append(
            {
                "role": role,
                "label": ROLE_LABELS.get(role, role),
                "description": str(spec.get("description", "")),
                "allowed_departments": list(spec.get("allowed_departments", [])),
                "max_confidentiality": str(spec.get("max_confidentiality", "")),
                "bypass": bool(spec.get("bypass", False)),
                "capabilities": capabilities_for(role, settings),
            }
        )
    return rows


def update_capabilities(
    role: str,
    values: dict[str, bool],
    settings: Settings | None = None,
) -> list[dict[str, Any]]:
    if role not in ROLES:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rôle inconnu")
    policy = load_policy(settings)
    roles = policy.setdefault("roles", {})
    spec = roles.setdefault(role, {})
    current = capabilities_for(role, settings)
    current.update({name: bool(values[name]) for name in CAPABILITIES if name in values})
    spec["capabilities"] = current
    save_policy(policy, settings)
    return role_matrix(settings)
