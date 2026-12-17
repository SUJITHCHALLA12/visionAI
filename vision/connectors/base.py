"""Connector scaffold — the Phase 2 plugin shape (issue #4).

Per VISION-PLAN.md §13, a connector is three parts: a **manifest**
(name, service, exact permissions, read/write per action), an **adapter**
(the code that talks to the service, official API first, always), and
**tests** with mocked responses. Rules enforced here, not by convention:

- Every action declares its approval-gate class (:class:`Action`) in the
  manifest. Reads are free; outbound/destructive actions go through the
  gate, and the kill switch blocks them. Holding a credential is never
  permission to use it silently.
- The registry refuses undeclared actions, so an adapter cannot quietly
  grow a capability its manifest does not list.
- Official APIs only. Unofficial bridges that automate a personal
  account (e.g. Baileys-style WhatsApp libraries) are out of bounds —
  WhatsApp, when it lands, uses the official WhatsApp Business Platform
  API on a separate number, last (VISION-PLAN.md §9/§12).
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

from ..gates import Action, Gate


class ConnectorError(RuntimeError):
    """A connector call failed; the message never contains credentials."""


class ConnectorDenied(PermissionError):
    """The approval gate (or kill switch) refused a connector action."""


@dataclass(frozen=True)
class ConnectorAction:
    name: str
    action: Action  # gate class: READ is free, the rest ask a human
    description: str

    @property
    def is_write(self) -> bool:
        return self.action is not Action.READ


@dataclass(frozen=True)
class ConnectorManifest:
    name: str  # registry key, e.g. "github"
    service: str  # human name, e.g. "GitHub"
    description: str
    permissions: tuple[str, ...]  # least-privilege scopes the token needs
    actions: tuple[ConnectorAction, ...]
    official_api: bool = True
    docs: str = ""  # setup notes path/URL

    def action_named(self, name: str) -> ConnectorAction:
        for declared in self.actions:
            if declared.name == name:
                return declared
        raise ConnectorError(
            f"Connector {self.name!r} does not declare action {name!r} "
            f"(declared: {', '.join(a.name for a in self.actions)})."
        )

    def as_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "service": self.service,
            "description": self.description,
            "permissions": list(self.permissions),
            "official_api": self.official_api,
            "actions": [
                {"name": a.name, "gate": a.action.value, "write": a.is_write,
                 "description": a.description}
                for a in self.actions
            ],
        }


class Connector(ABC):
    """Base adapter. Subclasses set ``manifest`` and implement ``execute``."""

    manifest: ConnectorManifest

    @abstractmethod
    def execute(self, action_name: str, **kwargs: Any) -> Any:
        """Run one declared action. Called only after the gate approves."""

    def health(self) -> dict[str, Any]:
        """Cheap, offline self-description for status output (no network)."""
        return {"name": self.manifest.name, "configured": True}


class ConnectorRegistry:
    """Holds connectors and runs their actions through the approval gate."""

    def __init__(self, gate: Gate) -> None:
        self.gate = gate
        self._connectors: dict[str, Connector] = {}

    def register(self, connector: Connector) -> None:
        name = connector.manifest.name
        if name in self._connectors:
            raise ConnectorError(f"Connector {name!r} is already registered.")
        if not connector.manifest.official_api:
            raise ConnectorError(
                f"Connector {name!r} does not use an official API; "
                "Vision connectors are official-APIs-only."
            )
        self._connectors[name] = connector

    def get(self, name: str) -> Connector:
        try:
            return self._connectors[name]
        except KeyError:
            raise ConnectorError(
                f"Unknown connector {name!r} "
                f"(registered: {', '.join(sorted(self._connectors)) or 'none'})."
            ) from None

    def manifests(self) -> list[dict[str, Any]]:
        return [c.manifest.as_dict() for c in self._connectors.values()]

    def run(self, connector_name: str, action_name: str, **kwargs: Any) -> Any:
        """Gate-check, then execute. Denied actions never reach the adapter."""
        connector = self.get(connector_name)
        declared = connector.manifest.action_named(action_name)
        description = f"connector {connector_name}.{action_name}"
        if not self.gate.check(declared.action, description):
            raise ConnectorDenied(
                f"Approval gate denied {description}. "
                "Tell Sujith what you wanted to do and why."
            )
        return connector.execute(action_name, **kwargs)
