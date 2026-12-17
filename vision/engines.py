"""Engine discovery — the Engine layer, in OpenJarvis's shape.

An *engine* is a place models live: the cloud account, the local
OpenAI-compatible server (Ollama by default), or the built-in demo.
Discovery probes every engine for health and asks the healthy local
server which models it actually has, so the rest of Vision works from
what is true right now — not from what the config hopes is true.

The router still owns the actual calls; this layer only reports.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .config import Settings
from .models import ModelRouter


@dataclass
class EngineInfo:
    name: str                       # "cloud" | "local" | "fake"
    kind: str                       # human label
    healthy: bool
    models: list[str] = field(default_factory=list)
    detail: str = ""

    def as_dict(self) -> dict[str, object]:
        return {
            "name": self.name,
            "kind": self.kind,
            "healthy": self.healthy,
            "models": self.models,
            "detail": self.detail,
        }


def discover_engines(settings: Settings, router: ModelRouter) -> list[EngineInfo]:
    """All engines, healthiest route first — the router's own preference
    order for a simple task (local, then cloud), with the demo last."""
    if settings.fake_model:
        return [EngineInfo("fake", "built-in demo model", True,
                           ["vision-demo"], "VISION_FAKE_MODEL=1")]

    engines: list[EngineInfo] = []

    local_ok = router.local_available()
    local_models = router.discovered_models("local") if local_ok else []
    engines.append(EngineInfo(
        "local", f"local server ({settings.local_base_url})", local_ok,
        local_models,
        f"{len(local_models)} model(s) served" if local_ok else "not reachable",
    ))

    cloud_ok = router.cloud_available()
    engines.append(EngineInfo(
        "cloud", "OpenAI cloud", cloud_ok,
        [settings.cloud_model] if cloud_ok else [],
        "API key configured" if cloud_ok else "no API key",
    ))
    return engines


def preferred_engine(settings: Settings, router: ModelRouter) -> str | None:
    """The engine a simple task would use right now, or None if none can."""
    try:
        return router.pick_provider("auto", "simple")
    except Exception:
        return None
