"""Shell connector: argv-only, approval-gated, sandbox cwd (Slice 2)."""
from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

from ..gates import Action
from .base import Connector, ConnectorAction, ConnectorError, ConnectorManifest
from .files import confine

MAX_OUTPUT = 64_000


class ShellConnector(Connector):
    manifest = ConnectorManifest(
        name="shell", service="Shell",
        description="Run an argv command in the sandbox (approval-gated).",
        permissions=("sandbox:execute",),
        actions=(ConnectorAction("run", Action.SHELL, "Run argv command, no shell"),),
        docs="docs/connectors.md",
    )

    def __init__(self, root: Path, timeout: float = 30.0) -> None:
        self.root = root.resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.timeout = timeout

    def execute(self, action_name: str, **kwargs: Any) -> Any:
        if action_name != "run":
            raise ConnectorError(f"Unknown action {action_name!r}")
        argv = kwargs.get("argv")
        if (not isinstance(argv, (list, tuple)) or not argv
                or not all(isinstance(a, str) and a for a in argv)):
            raise ConnectorError("argv must be a non-empty list of strings")
        cwd = confine(self.root, str(kwargs.get("cwd", ".")))
        timeout = min(float(kwargs.get("timeout", self.timeout)), self.timeout)
        try:
            proc = subprocess.run(list(argv), shell=False, cwd=cwd,
                                  capture_output=True, timeout=timeout,
                                  stdin=subprocess.DEVNULL)
        except subprocess.TimeoutExpired as exc:
            out = (exc.stdout or b"")[:MAX_OUTPUT]
            return {"argv": list(argv), "returncode": None, "timed_out": True,
                    "stdout": out.decode("utf-8", "replace"), "stderr": ""}
        except OSError as exc:
            raise ConnectorError(f"Could not run {argv[0]!r}: {exc}") from None
        return {"argv": list(argv), "returncode": proc.returncode, "timed_out": False,
                "stdout": proc.stdout[:MAX_OUTPUT].decode("utf-8", "replace"),
                "stderr": proc.stderr[:MAX_OUTPUT].decode("utf-8", "replace")}
