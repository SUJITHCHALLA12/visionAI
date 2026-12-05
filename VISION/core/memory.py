"""SQLite persistence: conversation history, dedup, pending confirmations, audit.

Every query that touches conversation data is scoped by conversation_key.
Three concerns are kept in separate tables (history / operational / audit).
This is conversation history only: there is deliberately NO durable "facts"
memory yet (needs retention/deletion decisions first).
"""
from __future__ import annotations

import json
import sqlite3
import threading
import time
from dataclasses import dataclass

SCHEMA = """
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_key TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('user','assistant')),
    content TEXT NOT NULL,
    created_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_messages_conv ON messages (conversation_key, id);

CREATE TABLE IF NOT EXISTS processed_events (
    platform TEXT NOT NULL,
    conversation_key TEXT NOT NULL,
    message_id TEXT NOT NULL,
    created_at REAL NOT NULL,
    PRIMARY KEY (platform, conversation_key, message_id)
);

CREATE TABLE IF NOT EXISTS pending_actions (
    code TEXT NOT NULL,
    conversation_key TEXT NOT NULL,
    tool_name TEXT NOT NULL,
    arguments_json TEXT NOT NULL,
    expires_at REAL NOT NULL,
    PRIMARY KEY (conversation_key, code)
);

CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts REAL NOT NULL,
    trace_id TEXT NOT NULL,
    conversation_key TEXT NOT NULL,
    event TEXT NOT NULL,
    detail TEXT NOT NULL DEFAULT ''
);
"""


@dataclass(frozen=True)
class PendingAction:
    code: str
    tool_name: str
    arguments: dict


class ConversationStore:
    def __init__(self, path: str = "vision.db") -> None:
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._conn.executescript(SCHEMA)
        self._migrate_event_scope()
        self._conn.commit()

    def _migrate_event_scope(self) -> None:
        """Upgrade databases created before event IDs were conversation-scoped.

        Old records have no recoverable conversation identity. Preserve them
        under a sentinel scope so they cannot suppress a real conversation's
        event after upgrade.
        """
        columns = {row[1] for row in self._conn.execute("PRAGMA table_info(processed_events)")}
        if "conversation_key" in columns:
            return
        with self._lock, self._conn:
            self._conn.execute("ALTER TABLE processed_events RENAME TO processed_events_legacy")
            self._conn.execute(
                "CREATE TABLE processed_events ("
                "platform TEXT NOT NULL, conversation_key TEXT NOT NULL, "
                "message_id TEXT NOT NULL, created_at REAL NOT NULL, "
                "PRIMARY KEY (platform, conversation_key, message_id))"
            )
            self._conn.execute(
                "INSERT INTO processed_events (platform, conversation_key, message_id, created_at) "
                "SELECT platform, '', message_id, created_at FROM processed_events_legacy"
            )
            self._conn.execute("DROP TABLE processed_events_legacy")

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    # ---- conversation history -------------------------------------------
    def append(self, key: str, role: str, content: str) -> None:
        with self._lock, self._conn:
            self._conn.execute(
                "INSERT INTO messages (conversation_key, role, content, created_at) VALUES (?,?,?,?)",
                (key, role, content, time.time()),
            )

    def recent(self, key: str, limit: int) -> list[dict[str, str]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT role, content FROM messages WHERE conversation_key = ? "
                "ORDER BY id DESC LIMIT ?",
                (key, limit),
            ).fetchall()
        return [{"role": r, "content": c} for r, c in reversed(rows)]

    def clear(self, key: str) -> int:
        with self._lock, self._conn:
            cur = self._conn.execute("DELETE FROM messages WHERE conversation_key = ?", (key,))
            self._conn.execute("DELETE FROM pending_actions WHERE conversation_key = ?", (key,))
            return cur.rowcount

    # ---- webhook / event dedup ------------------------------------------
    def claim_event(self, platform: str, conversation_key: str, message_id: str) -> bool:
        """True if this is the first time we see the event."""
        with self._lock, self._conn:
            cur = self._conn.execute(
                "INSERT OR IGNORE INTO processed_events "
                "(platform, conversation_key, message_id, created_at) VALUES (?,?,?,?)",
                (platform, conversation_key, message_id, time.time()),
            )
            return cur.rowcount == 1

    def release_event(self, platform: str, conversation_key: str, message_id: str) -> None:
        """Let a provider retry succeed after a failed attempt."""
        with self._lock, self._conn:
            self._conn.execute(
                "DELETE FROM processed_events WHERE platform = ? AND conversation_key = ? AND message_id = ?",
                (platform, conversation_key, message_id),
            )

    # ---- pending confirmations (scoped to the conversation) ---------------
    def create_pending(self, key: str, code: str, tool_name: str, arguments: dict, ttl: int) -> None:
        with self._lock, self._conn:
            self._conn.execute(
                "INSERT OR REPLACE INTO pending_actions VALUES (?,?,?,?,?)",
                (code, key, tool_name, json.dumps(arguments), time.time() + ttl),
            )

    def pop_pending(self, key: str, code: str) -> PendingAction | None:
        """Single-use: returns and deletes. Wrong conversation => None."""
        with self._lock, self._conn:
            row = self._conn.execute(
                "SELECT tool_name, arguments_json, expires_at FROM pending_actions "
                "WHERE conversation_key = ? AND code = ?",
                (key, code),
            ).fetchone()
            if row is None:
                return None
            self._conn.execute(
                "DELETE FROM pending_actions WHERE conversation_key = ? AND code = ?", (key, code)
            )
        tool_name, args_json, expires_at = row
        if expires_at < time.time():
            return None
        return PendingAction(code, tool_name, json.loads(args_json))

    # ---- audit ------------------------------------------------------------
    def audit(self, trace_id: str, key: str, event: str, detail: str = "") -> None:
        # Detail should be metadata (tool names, outcomes), not message content.
        with self._lock, self._conn:
            self._conn.execute(
                "INSERT INTO audit_log (ts, trace_id, conversation_key, event, detail) VALUES (?,?,?,?,?)",
                (time.time(), trace_id, key, event, detail[:500]),
            )

    def audit_events(self, key: str) -> list[tuple[str, str]]:
        with self._lock:
            return self._conn.execute(
                "SELECT event, detail FROM audit_log WHERE conversation_key = ? ORDER BY id", (key,)
            ).fetchall()
