"""Phase 2 connectors: manifest + adapter + tests, official APIs only.

Build order (VISION-PLAN.md §13): Files -> Shell -> GitHub -> Telegram ->
Browser -> Instagram (read) -> Instagram DM (gated send) -> LinkedIn
(draft-only) -> WhatsApp (official Business Platform API, last; never an
unofficial personal-account bridge). GitHub lands first here because it
proves the whole shape — manifest, gate classes, vault-held token, mocked
tests — against a real official API.
"""
from __future__ import annotations

from .base import (
    Connector,
    ConnectorAction,
    ConnectorDenied,
    ConnectorError,
    ConnectorManifest,
    ConnectorRegistry,
)
from .files import FilesConnector
from .github import GitHubConnector
from .shell import ShellConnector

__all__ = [
    "Connector",
    "ConnectorAction",
    "ConnectorDenied",
    "ConnectorError",
    "ConnectorManifest",
    "ConnectorRegistry",
    "GitHubConnector",
    "FilesConnector",
    "ShellConnector",
]
