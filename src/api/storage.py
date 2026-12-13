from __future__ import annotations

import hashlib
import json
import secrets
import sqlite3
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from src.config import Settings, get_settings
from src.permissions.db import init_db

_SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS conversations (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    title TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id TEXT NOT NULL,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    payload TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_sessions_user ON sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_conversations_user ON conversations(user_id);
CREATE INDEX IF NOT EXISTS idx_messages_conversation ON messages(conversation_id);
"""


def _connect(settings: Settings) -> sqlite3.Connection:
    settings.users_db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(settings.users_db_path, timeout=15)
    connection.row_factory = sqlite3.Row
    return connection


def migrate(settings: Settings | None = None) -> None:
    settings = settings or get_settings()
    init_db(settings)
    with _connect(settings) as connection:
        connection.executescript(_SCHEMA)
        columns = {row["name"] for row in connection.execute("PRAGMA table_info(users)")}
        if "password_hash" not in columns:
            connection.execute("ALTER TABLE users ADD COLUMN password_hash TEXT")
        if "is_active" not in columns:
            connection.execute("ALTER TABLE users ADD COLUMN is_active INTEGER NOT NULL DEFAULT 1")


def set_password_hash(user_id: str, password_hash: str, settings: Settings | None = None) -> None:
    settings = settings or get_settings()
    migrate(settings)
    with _connect(settings) as connection:
        connection.execute(
            "UPDATE users SET password_hash = ? WHERE user_id = ?",
            (password_hash, user_id),
        )


def get_password_hash(user_id: str, settings: Settings | None = None) -> str | None:
    settings = settings or get_settings()
    with _connect(settings) as connection:
        row = connection.execute(
            "SELECT password_hash FROM users WHERE user_id = ?", (user_id,)
        ).fetchone()
    return str(row["password_hash"]) if row and row["password_hash"] else None


def is_active_user(user_id: str, settings: Settings | None = None) -> bool:
    settings = settings or get_settings()
    with _connect(settings) as connection:
        row = connection.execute(
            "SELECT is_active FROM users WHERE user_id = ?", (user_id,)
        ).fetchone()
    return bool(row["is_active"]) if row else False


def create_session(user_id: str, settings: Settings | None = None, ttl_hours: int = 8) -> str:
    settings = settings or get_settings()
    token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    now = datetime.now(UTC)
    expires = now + timedelta(hours=ttl_hours)
    with _connect(settings) as connection:
        connection.execute("DELETE FROM sessions WHERE expires_at < ?", (now.isoformat(),))
        connection.execute(
            "INSERT INTO sessions (token_hash, user_id, created_at, expires_at) VALUES (?, ?, ?, ?)",
            (token_hash, user_id, now.isoformat(), expires.isoformat()),
        )
    return token


def session_user_id(token: str, settings: Settings | None = None) -> str | None:
    settings = settings or get_settings()
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    with _connect(settings) as connection:
        row = connection.execute(
            "SELECT user_id, expires_at FROM sessions WHERE token_hash = ?", (token_hash,)
        ).fetchone()
    if row is None:
        return None
    if datetime.fromisoformat(str(row["expires_at"])) <= datetime.now(UTC):
        delete_session(token, settings)
        return None
    return str(row["user_id"])


def delete_session(token: str, settings: Settings | None = None) -> None:
    settings = settings or get_settings()
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    with _connect(settings) as connection:
        connection.execute("DELETE FROM sessions WHERE token_hash = ?", (token_hash,))


def delete_sessions_for_user(user_id: str, settings: Settings | None = None) -> None:
    settings = settings or get_settings()
    with _connect(settings) as connection:
        connection.execute("DELETE FROM sessions WHERE user_id = ?", (user_id,))


def create_conversation(user_id: str, title: str, settings: Settings | None = None) -> dict[str, Any]:
    settings = settings or get_settings()
    conversation_id = secrets.token_urlsafe(12)
    now = datetime.now(UTC).isoformat()
    with _connect(settings) as connection:
        connection.execute(
            "INSERT INTO conversations (id, user_id, title, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
            (conversation_id, user_id, title[:160], now, now),
        )
    return {"id": conversation_id, "user_id": user_id, "title": title[:160], "created_at": now, "updated_at": now}


def list_conversations(user_id: str, settings: Settings | None = None) -> list[dict[str, Any]]:
    settings = settings or get_settings()
    with _connect(settings) as connection:
        rows = connection.execute(
            """
            SELECT c.id, c.title, c.created_at, c.updated_at,
                   (SELECT COUNT(*) FROM messages m WHERE m.conversation_id = c.id) AS message_count
            FROM conversations c WHERE c.user_id = ? ORDER BY c.updated_at DESC
            """,
            (user_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def get_conversation(user_id: str, conversation_id: str, settings: Settings | None = None) -> dict[str, Any] | None:
    settings = settings or get_settings()
    with _connect(settings) as connection:
        row = connection.execute(
            "SELECT id, user_id, title, created_at, updated_at FROM conversations WHERE id = ? AND user_id = ?",
            (conversation_id, user_id),
        ).fetchone()
    return dict(row) if row else None


def touch_conversation(conversation_id: str, settings: Settings | None = None) -> None:
    settings = settings or get_settings()
    with _connect(settings) as connection:
        connection.execute(
            "UPDATE conversations SET updated_at = ? WHERE id = ?",
            (datetime.now(UTC).isoformat(), conversation_id),
        )


def rename_conversation(conversation_id: str, title: str, settings: Settings | None = None) -> None:
    settings = settings or get_settings()
    with _connect(settings) as connection:
        connection.execute(
            "UPDATE conversations SET title = ?, updated_at = ? WHERE id = ?",
            (title[:160], datetime.now(UTC).isoformat(), conversation_id),
        )


def delete_conversation(conversation_id: str, settings: Settings | None = None) -> None:
    settings = settings or get_settings()
    with _connect(settings) as connection:
        connection.execute("DELETE FROM messages WHERE conversation_id = ?", (conversation_id,))
        connection.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))


def list_messages(conversation_id: str, settings: Settings | None = None) -> list[dict[str, Any]]:
    settings = settings or get_settings()
    with _connect(settings) as connection:
        rows = connection.execute(
            "SELECT role, content, payload, created_at FROM messages WHERE conversation_id = ? ORDER BY id",
            (conversation_id,),
        ).fetchall()
    return [
        {
            "role": str(row["role"]),
            "content": str(row["content"]),
            "payload": json.loads(str(row["payload"] or "{}")),
            "created_at": str(row["created_at"]),
        }
        for row in rows
    ]


def add_message(
    conversation_id: str,
    role: str,
    content: str,
    payload: dict[str, Any] | None,
    settings: Settings | None = None,
) -> None:
    settings = settings or get_settings()
    with _connect(settings) as connection:
        connection.execute(
            "INSERT INTO messages (conversation_id, role, content, payload, created_at) VALUES (?, ?, ?, ?, ?)",
            (
                conversation_id,
                role,
                content,
                json.dumps(payload or {}, ensure_ascii=False),
                datetime.now(UTC).isoformat(),
            ),
        )


def read_users_json(settings: Settings | None = None) -> list[dict[str, Any]]:
    settings = settings or get_settings()
    payload = json.loads(Path(settings.users_json).read_text(encoding="utf-8"))
    return payload if isinstance(payload, list) else []


def write_users_json(users: list[dict[str, Any]], settings: Settings | None = None) -> None:
    settings = settings or get_settings()
    path = Path(settings.users_json)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(users, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    init_db(settings)


def set_user_active(user_id: str, active: bool, settings: Settings | None = None) -> None:
    settings = settings or get_settings()
    with _connect(settings) as connection:
        connection.execute(
            "UPDATE users SET is_active = ? WHERE user_id = ?",
            (int(active), user_id),
        )


def remove_user(user_id: str, settings: Settings | None = None) -> None:
    settings = settings or get_settings()
    with _connect(settings) as connection:
        connection.execute("DELETE FROM sessions WHERE user_id = ?", (user_id,))
        connection.execute("DELETE FROM users WHERE user_id = ?", (user_id,))


def audit_count(action: str | None = None, settings: Settings | None = None) -> int:
    settings = settings or get_settings()
    with _connect(settings) as connection:
        if action:
            row = connection.execute(
                "SELECT COUNT(*) AS total FROM audit_log WHERE action = ?", (action,)
            ).fetchone()
        else:
            row = connection.execute("SELECT COUNT(*) AS total FROM audit_log").fetchone()
    return int(row["total"]) if row else 0


def audit_usage(days: int = 7, settings: Settings | None = None) -> list[dict[str, Any]]:
    settings = settings or get_settings()
    start = (datetime.now(UTC) - timedelta(days=days - 1)).date().isoformat()
    query = """
        SELECT substr(created_at, 1, 10) AS day,
               SUM(CASE WHEN action IN ('question_asked', 'search_documents') THEN 1 ELSE 0 END) AS questions,
               SUM(CASE WHEN allowed = 0 THEN 1 ELSE 0 END) AS blocked
        FROM audit_log WHERE substr(created_at, 1, 10) >= ?
        GROUP BY day ORDER BY day
    """
    with _connect(settings) as connection:
        rows = connection.execute(query, (start,)).fetchall()
    return [
        {
            "day": str(row["day"]),
            "questions": int(row["questions"] or 0),
            "blocked": int(row["blocked"] or 0),
        }
        for row in rows
    ]
