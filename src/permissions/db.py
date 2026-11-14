"""SQLite user store and audit log.

The database is built from ``data/users.json`` so the JSON file remains the
single source of truth for the synthetic users.  SQLite is used at runtime for
lookups and for an append-only audit trail of assistant requests.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.config import Settings, get_settings

_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT,
    role TEXT NOT NULL,
    department TEXT,
    job_title TEXT,
    manager_id TEXT
);

CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    user_id TEXT NOT NULL,
    action TEXT NOT NULL,
    detail TEXT,
    allowed INTEGER NOT NULL,
    metadata TEXT
);

CREATE INDEX IF NOT EXISTS idx_audit_user ON audit_log(user_id);
"""


def _connect(settings: Settings) -> sqlite3.Connection:
    settings.users_db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(settings.users_db_path)
    connection.row_factory = sqlite3.Row
    return connection


def init_db(settings: Settings | None = None, reset: bool = False) -> int:
    """Create the schema and upsert users from ``users.json``.

    Returns the number of users written.
    """
    settings = settings or get_settings()
    users_payload = json.loads(settings.users_json.read_text(encoding="utf-8"))
    with _connect(settings) as connection:
        if reset:
            connection.executescript("DROP TABLE IF EXISTS users; DROP TABLE IF EXISTS audit_log;")
        connection.executescript(_SCHEMA)
        connection.executemany(
            """
            INSERT INTO users (user_id, name, email, role, department, job_title, manager_id)
            VALUES (:user_id, :name, :email, :role, :department, :job_title, :manager_id)
            ON CONFLICT(user_id) DO UPDATE SET
                name=excluded.name,
                email=excluded.email,
                role=excluded.role,
                department=excluded.department,
                job_title=excluded.job_title,
                manager_id=excluded.manager_id
            """,
            users_payload,
        )
    return len(users_payload)


def get_user_row(user_id: str, settings: Settings | None = None) -> dict[str, Any] | None:
    """Return one user row as a dict, or ``None`` if unknown."""
    settings = settings or get_settings()
    init_db(settings)
    with _connect(settings) as connection:
        row = connection.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()
    return dict(row) if row else None


def list_users(settings: Settings | None = None) -> list[dict[str, Any]]:
    """Return all users ordered by ``user_id``."""
    settings = settings or get_settings()
    init_db(settings)
    with _connect(settings) as connection:
        rows = connection.execute("SELECT * FROM users ORDER BY user_id").fetchall()
    return [dict(row) for row in rows]


def log_audit_event(
    *,
    user_id: str,
    action: str,
    detail: str = "",
    allowed: bool = True,
    metadata: dict[str, Any] | None = None,
    settings: Settings | None = None,
) -> None:
    """Append an audit event (best effort, never breaks the request)."""
    settings = settings or get_settings()
    if not settings.audit_log_enabled:
        return
    try:
        init_db(settings)
        with _connect(settings) as connection:
            connection.execute(
                """
                INSERT INTO audit_log (created_at, user_id, action, detail, allowed, metadata)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    datetime.now(timezone.utc).isoformat(),
                    user_id,
                    action,
                    detail[:2000],
                    int(allowed),
                    json.dumps(metadata or {}, ensure_ascii=False),
                ),
            )
    except sqlite3.Error:  # pragma: no cover - audit must not break the app
        pass


def recent_audit_events(limit: int = 50, settings: Settings | None = None) -> list[dict[str, Any]]:
    """Return the most recent audit events (used by the UI debug panel)."""
    settings = settings or get_settings()
    init_db(settings)
    with _connect(settings) as connection:
        rows = connection.execute(
            "SELECT * FROM audit_log ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    return [dict(row) for row in rows]


def main() -> None:
    """CLI: initialise the database and print users."""
    settings = get_settings()
    count = init_db(settings, reset=True)
    print(f"Initialised {settings.users_db_path} with {count} users.")
    for user in list_users(settings):
        print(f"  {user['user_id']}  {user['name']:<18} role={user['role']:<9} dept={user['department']}")


if __name__ == "__main__":
    main()
