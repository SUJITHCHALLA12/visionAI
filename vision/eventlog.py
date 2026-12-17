"""Append-only event log (JSON Lines).

Every task, model call, tool action, approval and refusal lands here.
It is Vision's audit trail, the Tester's evidence, and the source of
the daily digest and the monthly spend figure.
"""
from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def _now() -> datetime:
    return datetime.now(UTC)


class EventLog:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def write(self, kind: str, **data: Any) -> dict[str, Any]:
        event = {"ts": _now().isoformat(), "kind": kind, **data}
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(event, ensure_ascii=False) + "\n")
        return event

    def read_all(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        events: list[dict[str, Any]] = []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                try:
                    events.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
        return events

    def tail(self, n: int = 20) -> list[dict[str, Any]]:
        return self.read_all()[-n:]

    def month_cost_inr(self) -> float:
        """Total estimated cloud spend (INR) in the current calendar month."""
        prefix = _now().strftime("%Y-%m")
        total = 0.0
        for event in self.read_all():
            if event.get("kind") == "model_call" and str(event.get("ts", "")).startswith(prefix):
                total += float(event.get("cost_inr", 0.0))
        return round(total, 2)
