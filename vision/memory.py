"""Vision's persistent memory.

Deliberate, readable, correctable: one JSON file with three sections —
profile (who Sujith is, his goals and standing rules), projects
(per-project state) and notes (things Vision was told to remember).
Writes are atomic (temp file + rename) so a crash cannot corrupt it.
"""
from __future__ import annotations

import contextlib
import hashlib
import json
import os
import re
import sqlite3
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


class Memory:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._data: dict[str, Any] = {"profile": {}, "projects": {}, "notes": []}
        if self.path.exists():
            try:
                loaded = json.loads(self.path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    self._data.update(loaded)
            except json.JSONDecodeError:
                pass  # a corrupt memory starts clean rather than crashing the brain

    # -- persistence -----------------------------------------------------
    def _save(self) -> None:
        fd, tmp = tempfile.mkstemp(dir=str(self.path.parent), suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(self._data, fh, ensure_ascii=False, indent=2)
            os.replace(tmp, self.path)
        except BaseException:
            with contextlib.suppress(OSError):
                os.unlink(tmp)
            raise

    # -- profile ---------------------------------------------------------
    def set_profile(self, key: str, value: Any) -> None:
        self._data["profile"][key] = value
        self._save()

    def get_profile(self, key: str, default: Any = None) -> Any:
        return self._data["profile"].get(key, default)

    # -- projects --------------------------------------------------------
    def set_project(self, project: str, key: str, value: Any) -> None:
        self._data["projects"].setdefault(project, {})[key] = value
        self._save()

    def get_project(self, project: str) -> dict[str, Any]:
        return dict(self._data["projects"].get(project, {}))

    # -- notes -----------------------------------------------------------
    def remember(self, text: str, tags: list[str] | None = None) -> dict[str, Any]:
        note = {
            "ts": datetime.now(UTC).isoformat(),
            "text": text,
            "tags": tags or [],
        }
        self._data["notes"].append(note)
        self._save()
        return note

    def recall(self, query: str, limit: int = 5) -> list[dict[str, Any]]:
        """Simple keyword recall over notes and profile values."""
        words = [w for w in query.lower().split() if len(w) > 2]
        scored: list[tuple[int, dict[str, Any]]] = []
        for note in self._data["notes"]:
            hay = (note.get("text", "") + " " + " ".join(note.get("tags", []))).lower()
            score = sum(1 for w in words if w in hay)
            if score:
                scored.append((score, note))
        scored.sort(key=lambda pair: pair[0], reverse=True)
        return [note for _, note in scored[:limit]]

    # -- full-text search (SQLite FTS5 index over the same data) -----------
    @property
    def _index_path(self) -> Path:
        return self.path.with_name(self.path.stem + ".index.db")

    def _search_docs(self) -> list[tuple[str, str, str]]:
        """Everything searchable, flattened to (kind, ref, text) rows."""
        docs: list[tuple[str, str, str]] = []
        for i, note in enumerate(self._data["notes"]):
            text = note.get("text", "")
            tags = " ".join(note.get("tags", []))
            docs.append(("note", str(i), f"{text} {tags}".strip()))
        for key, value in self._data["profile"].items():
            docs.append(("profile", key, f"{key}: {value}"))
        for name, project in self._data["projects"].items():
            facts = "; ".join(f"{k}: {v}" for k, v in project.items())
            docs.append(("project", name, f"{name} — {facts}"))
        return docs

    def _signature(self) -> str:
        blob = json.dumps(self._data, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(blob.encode("utf-8")).hexdigest()

    def _ensure_index(self, conn: sqlite3.Connection) -> None:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS index_meta (key TEXT PRIMARY KEY, value TEXT)")
        row = conn.execute(
            "SELECT value FROM index_meta WHERE key = 'signature'").fetchone()
        if row and row[0] == self._signature():
            return
        conn.execute(
            "CREATE VIRTUAL TABLE IF NOT EXISTS docs USING fts5("
            "kind UNINDEXED, ref UNINDEXED, text)")
        conn.execute("DELETE FROM docs")
        conn.executemany("INSERT INTO docs (kind, ref, text) VALUES (?, ?, ?)",
                         self._search_docs())
        conn.execute(
            "INSERT OR REPLACE INTO index_meta (key, value) VALUES ('signature', ?)",
            (self._signature(),))
        conn.commit()

    def search(self, query: str, limit: int = 5) -> list[dict[str, Any]]:
        """Ranked full-text search across notes, profile and projects.

        Uses a BM25-ranked FTS5 index kept in a sidecar SQLite file and
        rebuilt whenever the memory changes. If FTS5 is unavailable on
        this Python build, falls back to the keyword scoring recall()
        has always used — search degrades, it never breaks.
        """
        terms = re.findall(r"[A-Za-z0-9_]+", query.lower())
        if not terms:
            return []
        try:
            conn = sqlite3.connect(str(self._index_path))
            try:
                self._ensure_index(conn)
                match = " OR ".join(f'"{t}"' for t in terms)
                rows = conn.execute(
                    "SELECT kind, ref, text, bm25(docs) AS score FROM docs "
                    "WHERE docs MATCH ? ORDER BY score LIMIT ?",
                    (match, limit)).fetchall()
                return [{"kind": kind, "ref": ref, "text": text,
                         "score": round(float(score), 3)}
                        for kind, ref, text, score in rows]
            finally:
                conn.close()
        except sqlite3.Error:
            scored: list[tuple[int, dict[str, Any]]] = []
            for kind, ref, text in self._search_docs():
                hay = text.lower()
                score = sum(1 for t in terms if t in hay)
                if score:
                    scored.append((score, {"kind": kind, "ref": ref,
                                           "text": text, "score": float(score)}))
            scored.sort(key=lambda pair: pair[0], reverse=True)
            return [doc for _, doc in scored[:limit]]

    # -- context for prompts ----------------------------------------------
    def context_summary(self, max_notes: int = 5) -> str:
        parts: list[str] = []
        profile = self._data["profile"]
        if profile:
            facts = "; ".join(f"{k}: {v}" for k, v in list(profile.items())[:12])
            parts.append(f"About Sujith — {facts}")
        if self._data["projects"]:
            names = ", ".join(sorted(self._data["projects"].keys()))
            parts.append(f"Active projects: {names}")
        notes = self._data["notes"][-max_notes:]
        if notes:
            recent = "; ".join(n["text"] for n in notes)
            parts.append(f"Recent notes: {recent}")
        return "\n".join(parts)
