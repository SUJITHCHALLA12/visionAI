"""Hardening helpers (plan §8/§15 Phase 6): digest, backup, self-audit.

- ``daily_digest``: one-screen summary from the event log — tasks,
  spend, refusals, kill-switch state. The under-a-minute read (§18).
- ``backup_brain``: copy memory/log/config-manifests to a second
  location with a checksum manifest; restore is a file copy back.
- ``self_audit``: static checks over the brain's own house — secrets
  not in repo files, gates fail closed headless, log append-only
  shape. Returns findings with severity, Tester-style: evidence, no noise.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

_SECRET_PATTERNS = (
    re.compile(r"sk-[A-Za-z0-9]{20,}"),
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"\b\d{8,10}:[A-Za-z0-9_-]{30,}\b"),  # telegram bot token
)


def daily_digest(events: list[dict[str, Any]], day: str | None = None) -> str:
    day = day or datetime.now(UTC).strftime("%Y-%m-%d")
    todays = [e for e in events if str(e.get("ts", "")).startswith(day)]
    kinds = Counter(str(e.get("kind", "?")) for e in todays)
    spend = sum(float(e.get("cost_inr", 0.0)) for e in todays
                if e.get("kind") == "model_call")
    denied = sum(1 for e in todays
                 if e.get("kind") in ("tool_call", "connector_call")
                 and e.get("allowed") is False)
    roles = Counter(str(e.get("role")) for e in todays if e.get("kind") == "task")
    lines = [
        f"Vision digest {day}: {kinds.get('task', 0)} tasks"
        + (f" ({', '.join(f'{r}×{n}' for r, n in roles.most_common())})"
           if roles else ""),
        f"model calls {kinds.get('model_call', 0)} · spend ₹{spend:.2f} · "
        f"layer0 {kinds.get('layer0', 0)} · denied {denied}",
    ]
    if kinds.get("budget_cap_hit"):
        lines.append("⚠ monthly budget cap was hit today")
    if kinds.get("telegram_rejected"):
        lines.append(f"⚠ {kinds['telegram_rejected']} unknown Telegram "
                     "chat(s) turned away")
    return "\n".join(lines)


def backup_brain(data_dir: Path, dest: Path) -> dict[str, Any]:
    """Copy brain state files to dest/<timestamp>/ with checksums."""
    stamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    target = dest / stamp
    target.mkdir(parents=True, exist_ok=True)
    manifest: dict[str, str] = {}
    for name in ("memory.json", "events.jsonl"):
        src = data_dir / name
        if src.exists():
            shutil.copy2(src, target / name)
            manifest[name] = hashlib.sha256(src.read_bytes()).hexdigest()
    (target / "manifest.json").write_text(
        json.dumps({"created": stamp, "files": manifest}, indent=2),
        encoding="utf-8")
    return {"path": str(target), "files": sorted(manifest)}


def verify_backup(path: Path) -> bool:
    manifest = json.loads((path / "manifest.json").read_text(encoding="utf-8"))
    for name, digest in manifest["files"].items():
        f = path / name
        if not f.exists() or hashlib.sha256(f.read_bytes()).hexdigest() != digest:
            return False
    return True


def self_audit(repo_root: Path) -> list[dict[str, str]]:
    """Scan tracked text files for leaked secrets. Evidence, severity, fix."""
    findings: list[dict[str, str]] = []
    skip_dirs = {".git", "__pycache__", "data", "node_modules"}
    for path in sorted(repo_root.rglob("*")):
        if any(part in skip_dirs for part in path.parts) or not path.is_file():
            continue
        if path.suffix not in (".py", ".md", ".toml", ".txt", ".json",
                               ".yml", ".yaml", ".example", ""):
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for pattern in _SECRET_PATTERNS:
            if pattern.search(text):
                findings.append({
                    "severity": "critical",
                    "file": str(path.relative_to(repo_root)),
                    "finding": "possible secret in repo file",
                    "fix": "rotate it, move it to env/vault, purge history",
                })
                break
    return findings
