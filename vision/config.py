"""Typed settings for Vision, loaded from the environment / a local .env.

This module is the *only* place that reads ``os.environ``. Every other
module receives a validated :class:`Settings` object, so configuration is
discoverable in one place and bad values fail fast at startup with a
readable error instead of surfacing mid-task.

No secret is ever stored in code. Keys come from the environment only,
and their ``repr`` is redacted so a stray log line cannot leak them.
See ``docs/secrets-vault-design.md`` for the planned vault (issue #3).
"""
from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlparse


class SettingsError(ValueError):
    """Raised when configuration is present but invalid."""


def _load_dotenv(path: Path) -> dict[str, str]:
    """Minimal .env loader (KEY=value lines), so the only dependency is the SDK.

    Returns the parsed mapping instead of mutating ``os.environ``; real
    environment variables win over .env values in :meth:`Settings.from_env`.
    """
    values: dict[str, str] = {}
    if not path.exists():
        return values
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def _parse_bool(name: str, raw: str) -> bool:
    lowered = raw.strip().lower()
    if lowered in ("1", "true", "yes", "on"):
        return True
    if lowered in ("", "0", "false", "no", "off"):
        return False
    raise SettingsError(
        f"{name} must be a boolean (1/0, true/false, yes/no), got {raw!r}."
    )


def _parse_float(name: str, raw: str) -> float:
    try:
        return float(raw)
    except ValueError:
        raise SettingsError(f"{name} must be a number, got {raw!r}.") from None


@dataclass
class Settings:
    """All of Vision's configuration, typed and validated.

    Field -> environment variable mapping (see .env.example):
    ``openai_api_key`` <- OPENAI_API_KEY, ``cloud_model`` <-
    VISION_CLOUD_MODEL, ``local_base_url`` <- VISION_LOCAL_BASE_URL,
    ``local_api_key`` <- VISION_LOCAL_API_KEY, ``local_model`` <-
    VISION_LOCAL_MODEL, ``fake_model`` <- VISION_FAKE_MODEL,
    ``monthly_cap_inr`` <- VISION_MONTHLY_CAP_INR,
    ``usd_inr`` <- VISION_USD_INR, ``data_dir`` <- VISION_DATA_DIR.
    """

    data_dir: Path
    openai_api_key: str = field(default="", repr=False)
    cloud_model: str = "gpt-4o-mini"
    local_base_url: str = "http://localhost:11434/v1"
    local_api_key: str = field(default="ollama", repr=False)
    local_model: str = "llama3.1:8b"
    fake_model: bool = False
    monthly_cap_inr: float = 500.0
    usd_inr: float = 83.0

    def __post_init__(self) -> None:
        self.data_dir = Path(self.data_dir).expanduser()
        if not self.cloud_model.strip():
            raise SettingsError("VISION_CLOUD_MODEL must not be empty.")
        if not self.local_model.strip():
            raise SettingsError("VISION_LOCAL_MODEL must not be empty.")
        parsed = urlparse(self.local_base_url)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            raise SettingsError(
                "VISION_LOCAL_BASE_URL must be an http(s) URL, "
                f"got {self.local_base_url!r}."
            )
        if self.monthly_cap_inr < 0:
            raise SettingsError(
                "VISION_MONTHLY_CAP_INR must be >= 0 (0 means no cap), "
                f"got {self.monthly_cap_inr}."
            )
        if self.usd_inr <= 0:
            raise SettingsError(f"VISION_USD_INR must be > 0, got {self.usd_inr}.")

    @classmethod
    def from_env(
        cls,
        base: Path | None = None,
        environ: Mapping[str, str] | None = None,
    ) -> Settings:
        """Build settings from ``environ`` (default: the real environment),
        falling back to a ``.env`` file next to ``base`` (default: cwd).

        No variable is strictly required: Vision boots with a cloud key,
        a local server, or demo mode (VISION_FAKE_MODEL=1). Invalid values
        raise :class:`SettingsError` immediately.
        """
        root = base or Path.cwd()
        env: dict[str, str] = dict(_load_dotenv(root / ".env"))
        env.update(os.environ if environ is None else environ)

        def get(name: str, default: str) -> str:
            value = env.get(name, default)
            return default if value == "" else value

        data_dir = Path(get("VISION_DATA_DIR", str(root / "data"))).expanduser()
        return cls(
            data_dir=data_dir,
            openai_api_key=env.get("OPENAI_API_KEY", ""),
            cloud_model=get("VISION_CLOUD_MODEL", "gpt-4o-mini"),
            local_base_url=get("VISION_LOCAL_BASE_URL", "http://localhost:11434/v1"),
            local_api_key=get("VISION_LOCAL_API_KEY", "ollama"),
            local_model=get("VISION_LOCAL_MODEL", "llama3.1:8b"),
            fake_model=_parse_bool("VISION_FAKE_MODEL", env.get("VISION_FAKE_MODEL", "")),
            monthly_cap_inr=_parse_float(
                "VISION_MONTHLY_CAP_INR", get("VISION_MONTHLY_CAP_INR", "500")
            ),
            usd_inr=_parse_float("VISION_USD_INR", get("VISION_USD_INR", "83")),
        )

    @property
    def sandbox_dir(self) -> Path:
        return self.data_dir / "sandbox"

    @property
    def memory_path(self) -> Path:
        return self.data_dir / "memory.json"

    @property
    def log_path(self) -> Path:
        return self.data_dir / "events.jsonl"

    def ensure_dirs(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.sandbox_dir.mkdir(parents=True, exist_ok=True)
