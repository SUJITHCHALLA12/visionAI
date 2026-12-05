"""Deterministic policy. The model PROPOSES tool calls; this code DECIDES.

READ       -> allowed
WRITE      -> allowed (only on platforms the tool lists, if restricted)
SENSITIVE  -> needs explicit user confirmation
bulk / requires_confirmation flags -> always need confirmation
Unknown or disabled tools -> denied
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from core.contracts import Platform


class Risk(str, Enum):
    READ = "read"
    WRITE = "write"
    SENSITIVE = "sensitive"


class Verdict(str, Enum):
    ALLOW = "allow"
    CONFIRM = "confirm"
    DENY = "deny"


@dataclass(frozen=True)
class Decision:
    verdict: Verdict
    reason: str = ""


class PolicyEngine:
    def __init__(self, disabled_tools: frozenset[str] = frozenset()) -> None:
        self.disabled_tools = disabled_tools

    def decide(self, spec, platform: Platform, *, confirmed: bool = False) -> Decision:
        """`spec` is a core.tool_manager.ToolSpec or None (unknown tool)."""
        if spec is None:
            return Decision(Verdict.DENY, "unknown tool")
        if spec.name in self.disabled_tools:
            return Decision(Verdict.DENY, "tool is disabled")
        if spec.allowed_platforms is not None and platform not in spec.allowed_platforms:
            return Decision(Verdict.DENY, f"tool not permitted on {platform.value}")
        needs_confirm = spec.risk == Risk.SENSITIVE or spec.requires_confirmation or spec.bulk
        if needs_confirm and not confirmed:
            return Decision(Verdict.CONFIRM, "user confirmation required")
        return Decision(Verdict.ALLOW)
