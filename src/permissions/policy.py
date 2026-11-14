"""Declarative RBAC policy and helpers shared by data generation and runtime.

The policy has two layers:

1. **Role policy** -- which departments and confidentiality levels a role can
   access at all.
2. **Document ACL** -- ``allowed_roles`` stored on every document/chunk.

A document is visible only when *both* layers allow it.  ``admin`` is the only
role with an explicit bypass.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

CONFIDENTIALITY_LEVELS: list[str] = ["public", "internal", "confidential", "restricted"]
CONFIDENTIALITY_RANK: dict[str, int] = {
    level: index for index, level in enumerate(CONFIDENTIALITY_LEVELS)
}
ROLES: list[str] = ["employe", "manager", "rh", "finance", "it", "admin"]
DEPARTMENTS: list[str] = ["hr", "it", "finance", "policy"]

ROLE_POLICY: dict[str, dict[str, Any]] = {
    "employe": {
        "description": "Collaborateur sans responsabilité d'encadrement.",
        "allowed_departments": ["policy", "hr", "it"],
        "max_confidentiality": "internal",
        "bypass": False,
    },
    "manager": {
        "description": "Manager d'équipe : accès aux documents internes et confidentiels de son périmètre.",
        "allowed_departments": ["policy", "hr", "it", "finance"],
        "max_confidentiality": "confidential",
        "bypass": False,
    },
    "rh": {
        "description": "Ressources humaines : accès complet aux documents RH.",
        "allowed_departments": ["policy", "hr"],
        "max_confidentiality": "restricted",
        "bypass": False,
    },
    "finance": {
        "description": "Finance : accès complet aux documents financiers.",
        "allowed_departments": ["policy", "finance"],
        "max_confidentiality": "restricted",
        "bypass": False,
    },
    "it": {
        "description": "Informatique : accès complet aux documents techniques.",
        "allowed_departments": ["policy", "it"],
        "max_confidentiality": "restricted",
        "bypass": False,
    },
    "admin": {
        "description": "Administration : accès à tous les départements et niveaux.",
        "allowed_departments": ["policy", "hr", "it", "finance"],
        "max_confidentiality": "restricted",
        "bypass": True,
    },
}

# Explicit document ACLs derived from department + confidentiality.
_DOCUMENT_ACL: dict[tuple[str, str], list[str]] = {
    ("hr", "public"): ROLES,
    ("hr", "internal"): ["employe", "manager", "rh", "admin"],
    ("hr", "confidential"): ["manager", "rh", "admin"],
    ("hr", "restricted"): ["rh", "admin"],
    ("it", "public"): ROLES,
    ("it", "internal"): ["employe", "manager", "it", "admin"],
    ("it", "confidential"): ["manager", "it", "admin"],
    ("it", "restricted"): ["it", "admin"],
    ("finance", "public"): ROLES,
    ("finance", "internal"): ["manager", "finance", "admin"],
    ("finance", "confidential"): ["manager", "finance", "admin"],
    ("finance", "restricted"): ["finance", "admin"],
    ("policy", "public"): ROLES,
    ("policy", "internal"): ROLES,
    ("policy", "confidential"): ["manager", "rh", "finance", "it", "admin"],
    ("policy", "restricted"): ["admin"],
}


def allowed_roles_for(department: str, confidentiality: str) -> list[str]:
    """Return the document ACL for a department/confidentiality pair."""
    try:
        return list(_DOCUMENT_ACL[(department, confidentiality)])
    except KeyError as exc:  # pragma: no cover - defensive
        raise ValueError(
            f"No ACL defined for department={department!r}, confidentiality={confidentiality!r}"
        ) from exc


def roles_policy_dict() -> dict[str, Any]:
    """Return the JSON-serialisable roles policy document."""
    return {
        "version": 1,
        "description": (
            "Politique RBAC du Secure Enterprise Knowledge Assistant. "
            "Un document est visible si son département et son niveau de confidentialité "
            "sont autorisés pour le rôle ET si le rôle figure dans allowed_roles."
        ),
        "confidentiality_levels": CONFIDENTIALITY_LEVELS,
        "departments": DEPARTMENTS,
        "admin_bypass": True,
        "roles": ROLE_POLICY,
    }


def load_roles_policy(path: Path) -> dict[str, Any]:
    """Load ``roles_policy.json`` from disk."""
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def validate_roles_policy(policy: dict[str, Any]) -> None:
    """Validate the shape of a roles policy (raises ``ValueError``)."""
    levels = policy.get("confidentiality_levels")
    if levels != CONFIDENTIALITY_LEVELS:
        raise ValueError("roles_policy.json: unexpected confidentiality_levels")
    roles = policy.get("roles", {})
    for role in ROLES:
        if role not in roles:
            raise ValueError(f"roles_policy.json: missing role {role!r}")
        spec = roles[role]
        if not set(spec.get("allowed_departments", [])) <= set(DEPARTMENTS):
            raise ValueError(f"roles_policy.json: invalid departments for {role!r}")
        if spec.get("max_confidentiality") not in CONFIDENTIALITY_RANK:
            raise ValueError(f"roles_policy.json: invalid max_confidentiality for {role!r}")
