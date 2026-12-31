"""Layer-0: model-free fast path.

Deterministic tasks answered without any model call — free, instant,
and working even when no provider is reachable or the budget cap is
hit. Only safe, local, reversible actions live here: clock/date,
remembering a note, recalling memory, and help text. Anything else
returns None and falls through to the council/model loop unchanged.
"""
from __future__ import annotations

import re
from datetime import datetime

from .memory import Memory

_TIME_RE = re.compile(r"^(what('?s| is) the )?(time|current time)\??$", re.I)
_DATE_RE = re.compile(r"^(what('?s| is) )?(today'?s date|the date|date|day)\??$", re.I)
_REMEMBER_RE = re.compile(r"^remember[:\s]+(.+)$", re.I | re.S)
_RECALL_RE = re.compile(r"^(recall|search memory( for)?)[:\s]+(.+)$", re.I | re.S)
_HELP = {"help", "/help", "what can you do", "what can you do?"}


def layer0(task: str, memory: Memory, now: datetime | None = None) -> str | None:
    """Answer a deterministic task, or None to fall through to the model."""
    text = task.strip()
    moment = now or datetime.now().astimezone()
    if _TIME_RE.match(text):
        return f"It's {moment:%I:%M %p} ({moment:%Z})."
    if _DATE_RE.match(text):
        return f"Today is {moment:%A, %d %B %Y}."
    match = _REMEMBER_RE.match(text)
    if match:
        note = match.group(1).strip()
        if note:
            memory.remember(note)
            return f"Remembered: {note}"
        return None
    match = _RECALL_RE.match(text)
    if match:
        query = match.group(3).strip()
        hits = memory.search(query) if query else []
        if not hits:
            return f"Nothing in memory matches '{query}'."
        lines = [f"- {hit['text']}" for hit in hits[:5]]
        return "From memory:\n" + "\n".join(lines)
    if text.lower() in _HELP:
        return ("Layer-0 (no model needed): ask the time/date, "
                "'remember: <note>', or 'recall <words>'. "
                "Everything else goes to the council.")
    return None
