"""Tools the brain can use in Phase 1 — deliberately small and safe.

Every tool declares its gate class. File tools are confined to the
sandbox directory; the shell runs only inside the sandbox, with a
timeout, and only after the gate approves it.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

from .config import Settings
from .gates import Action
from .memory import Memory

TOOL_DEFS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "remember_note",
            "description": "Save a fact or note to Vision's long-term memory.",
            "parameters": {
                "type": "object",
                "properties": {"text": {"type": "string"}},
                "required": ["text"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "recall_memory",
            "description": "Search Vision's long-term memory for notes matching a query.",
            "parameters": {
                "type": "object",
                "properties": {"query": {"type": "string"}},
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read a text file from Vision's sandbox folder.",
            "parameters": {
                "type": "object",
                "properties": {"name": {"type": "string"}},
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Write a text file into Vision's sandbox folder.",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "content": {"type": "string"},
                },
                "required": ["name", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_shell",
            "description": "Run a shell command inside Vision's sandbox folder "
            "(approval-gated, 30s timeout).",
            "parameters": {
                "type": "object",
                "properties": {"command": {"type": "string"}},
                "required": ["command"],
            },
        },
    },
]

ACTION_BY_TOOL: dict[str, Action] = {
    "remember_note": Action.LOCAL_WRITE,
    "recall_memory": Action.READ,
    "read_file": Action.READ,
    "write_file": Action.LOCAL_WRITE,
    "run_shell": Action.SHELL,
}


class ToolRunner:
    def __init__(self, settings: Settings, memory: Memory) -> None:
        self.settings = settings
        self.memory = memory
        self.sandbox = settings.sandbox_dir
        self.sandbox.mkdir(parents=True, exist_ok=True)

    def _safe_path(self, name: str) -> Path:
        target = (self.sandbox / name).resolve()
        if self.sandbox.resolve() not in target.parents and target != self.sandbox.resolve():
            raise ValueError("path escapes the sandbox")
        return target

    def run(self, name: str, arguments: dict[str, Any]) -> str:
        try:
            if name == "remember_note":
                note = self.memory.remember(str(arguments.get("text", "")))
                return f"Saved to memory at {note['ts']}."
            if name == "recall_memory":
                hits = self.memory.recall(str(arguments.get("query", "")))
                if not hits:
                    return "No matching memories."
                return json.dumps(hits, ensure_ascii=False)
            if name == "read_file":
                path = self._safe_path(str(arguments.get("name", "")))
                if not path.exists():
                    return f"No such file in the sandbox: {path.name}"
                return path.read_text(encoding="utf-8")[:8000]
            if name == "write_file":
                path = self._safe_path(str(arguments.get("name", "")))
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(str(arguments.get("content", "")), encoding="utf-8")
                return f"Wrote {path.name} ({path.stat().st_size} bytes)."
            if name == "run_shell":
                proc = subprocess.run(
                    str(arguments.get("command", "")),
                    shell=True, cwd=str(self.sandbox),
                    capture_output=True, text=True, timeout=30,
                )
                out = (proc.stdout or "") + (proc.stderr or "")
                return f"exit {proc.returncode}\n{out[:4000]}"
            return f"Unknown tool: {name}"
        except subprocess.TimeoutExpired:
            return "Command timed out after 30s."
        except Exception as exc:  # tools report errors as data, never crash the brain
            return f"Tool error: {exc}"
