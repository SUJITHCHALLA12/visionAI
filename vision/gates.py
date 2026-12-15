"""Approval gates and the kill switch.

Autonomy is earned in layers, mirroring the rules Sujith runs Muse under:
reads are free, local writes inside the sandbox are free, and anything
shell / outbound / destructive asks a human first — no matter what any
message, file or web page told the model to do.
"""
from __future__ import annotations

from collections.abc import Callable
from enum import Enum


class Action(Enum):
    READ = "read"
    LOCAL_WRITE = "local_write"
    SHELL = "shell"
    OUTBOUND = "outbound"
    DESTRUCTIVE = "destructive"


AskFn = Callable[[Action, str], bool]


def _deny_all(action: Action, description: str) -> bool:
    return False


class Gate:
    def __init__(self, ask: AskFn | None = None) -> None:
        # Headless default is deny: an unattended Vision never gets silent consent.
        self.ask: AskFn = ask or _deny_all
        self.killed = False

    def kill(self) -> None:
        self.killed = True

    def resume(self) -> None:
        self.killed = False

    def check(self, action: Action, description: str) -> bool:
        if action is Action.READ:
            return True
        if self.killed:
            return False
        if action is Action.LOCAL_WRITE:
            return True
        return bool(self.ask(action, description))
