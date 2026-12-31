"""Files connector: sandbox-confined file access (Slice 2)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ..gates import Action
from .base import Connector, ConnectorAction, ConnectorError, ConnectorManifest

MAX_BYTES = 256_000


def confine(root: Path, rel: str) -> Path:
    if "\x00" in rel or Path(rel).is_absolute():
        raise ConnectorError(f"Disallowed path: {rel!r}")
    base = root.resolve()
    target = (base / rel).resolve()
    if target != base and base not in target.parents:
        raise ConnectorError(f"Path escapes sandbox: {rel!r}")
    return target


class FilesConnector(Connector):
    manifest = ConnectorManifest(
        name="files", service="Files",
        description="Read, list and write text files inside the sandbox.",
        permissions=("sandbox:read", "sandbox:write"),
        actions=(
            ConnectorAction("read_file", Action.READ, "Read a sandbox text file"),
            ConnectorAction("list_dir", Action.READ, "List a sandbox directory"),
            ConnectorAction("write_file", Action.LOCAL_WRITE, "Write a sandbox text file"),
        ),
        docs="docs/connectors.md",
    )

    def __init__(self, root: Path) -> None:
        self.root = root.resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def execute(self, action_name: str, **kwargs: Any) -> Any:
        path = str(kwargs.get("path", "."))
        target = confine(self.root, path)
        if action_name == "read_file":
            if not target.is_file():
                raise ConnectorError(f"No such file: {path}")
            raw = target.read_bytes()[: MAX_BYTES + 1]
            return {"path": path, "content": raw[:MAX_BYTES].decode("utf-8", "replace"),
                    "truncated": len(raw) > MAX_BYTES}
        if action_name == "list_dir":
            if not target.is_dir():
                raise ConnectorError(f"No such directory: {path}")
            return sorted(p.name + ("/" if p.is_dir() else "") for p in target.iterdir())
        if action_name == "write_file":
            data = str(kwargs.get("content", "")).encode()
            if len(data) > MAX_BYTES:
                raise ConnectorError("Write exceeds size limit")
            target.parent.mkdir(parents=True, exist_ok=True)
            confine(self.root, path)  # re-check after mkdir
            target.write_bytes(data)
            return {"path": path, "bytes": len(data)}
        raise ConnectorError(f"Unknown action {action_name!r}")
