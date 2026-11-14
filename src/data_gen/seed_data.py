"""Synthetic users and role assignments for the fictional company NovaTech."""

from __future__ import annotations

from typing import Any

USERS: list[dict[str, Any]] = [
    {
        "user_id": "u001",
        "name": "Alice Martin",
        "email": "alice.martin@nova-tech.example",
        "role": "employe",
        "department": "it",
        "job_title": "Ingénieure logiciel",
        "manager_id": "u003",
    },
    {
        "user_id": "u002",
        "name": "Benoît Dubois",
        "email": "benoit.dubois@nova-tech.example",
        "role": "employe",
        "department": "hr",
        "job_title": "Chargé de recrutement",
        "manager_id": "u009",
    },
    {
        "user_id": "u003",
        "name": "Chloé Bernard",
        "email": "chloe.bernard@nova-tech.example",
        "role": "manager",
        "department": "it",
        "job_title": "Responsable développement",
        "manager_id": "u006",
    },
    {
        "user_id": "u004",
        "name": "David Petit",
        "email": "david.petit@nova-tech.example",
        "role": "rh",
        "department": "hr",
        "job_title": "Responsable RH",
        "manager_id": "u007",
    },
    {
        "user_id": "u005",
        "name": "Emma Robert",
        "email": "emma.robert@nova-tech.example",
        "role": "finance",
        "department": "finance",
        "job_title": "Contrôleuse de gestion",
        "manager_id": "u007",
    },
    {
        "user_id": "u006",
        "name": "Farid Benali",
        "email": "farid.benali@nova-tech.example",
        "role": "it",
        "department": "it",
        "job_title": "Administrateur systèmes et sécurité",
        "manager_id": "u007",
    },
    {
        "user_id": "u007",
        "name": "Sophie Laurent",
        "email": "sophie.laurent@nova-tech.example",
        "role": "admin",
        "department": "direction",
        "job_title": "Directrice générale",
        "manager_id": None,
    },
    {
        "user_id": "u008",
        "name": "Gabriel Moreau",
        "email": "gabriel.moreau@nova-tech.example",
        "role": "employe",
        "department": "finance",
        "job_title": "Analyste financier",
        "manager_id": "u005",
    },
    {
        "user_id": "u009",
        "name": "Hélène Garcia",
        "email": "helene.garcia@nova-tech.example",
        "role": "manager",
        "department": "hr",
        "job_title": "Responsable paie et administration du personnel",
        "manager_id": "u004",
    },
    {
        "user_id": "u010",
        "name": "Inès Roux",
        "email": "ines.roux@nova-tech.example",
        "role": "manager",
        "department": "finance",
        "job_title": "Responsable comptabilité",
        "manager_id": "u005",
    },
]

#: One representative user per role, used to run evaluation questions.
REPRESENTATIVE_USER_BY_ROLE: dict[str, str] = {
    "employe": "u001",
    "manager": "u009",
    "rh": "u004",
    "finance": "u005",
    "it": "u006",
    "admin": "u007",
}
