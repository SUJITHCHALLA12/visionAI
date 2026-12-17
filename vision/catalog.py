"""Model catalog + hardware detection — the Intelligence layer.

Borrowed in shape from OpenJarvis (Stanford's local-first framework):
a model is a *spec*, not just a name — parameter count, context length,
memory footprint and preferred home — and the machine in front of us
decides what can actually run on it. The catalog is deliberately small:
the cloud models Vision is priced for, and the local models a personal
PC can realistically serve through Ollama.
"""
from __future__ import annotations

import os
import platform
import subprocess
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class ModelSpec:
    name: str
    provider: str            # "cloud" | "local"
    params_b: float          # billions of parameters (0 for cloud: undisclosed)
    context_tokens: int
    vram_gb: float           # approx on-disk/loaded footprint for local models
    quant: str = ""          # local quantisation the footprint assumes
    note: str = ""


BUILTIN_MODELS: tuple[ModelSpec, ...] = (
    # -- cloud (OpenAI; prices live in models.PRICE_USD_PER_1K) ------------
    ModelSpec("gpt-4o-mini", "cloud", 0, 128_000, 0, note="default cloud brain"),
    ModelSpec("gpt-4o", "cloud", 0, 128_000, 0, note="deepest cloud reasoning"),
    ModelSpec("gpt-4.1-mini", "cloud", 0, 1_000_000, 0),
    ModelSpec("gpt-4.1", "cloud", 0, 1_000_000, 0),
    # -- local (Ollama names; footprints assume Q4_K_M builds) -------------
    ModelSpec("llama3.2:1b", "local", 1.2, 128_000, 1.0, "Q4_K_M", "tiny fallback"),
    ModelSpec("llama3.2:3b", "local", 3.2, 128_000, 2.2, "Q4_K_M"),
    ModelSpec("mistral:7b", "local", 7.3, 32_000, 4.4, "Q4_K_M"),
    ModelSpec("qwen2.5:7b", "local", 7.6, 128_000, 4.7, "Q4_K_M"),
    ModelSpec("qwen2.5-coder:7b", "local", 7.6, 128_000, 4.7, "Q4_K_M",
              "coding-leaning twin of qwen2.5:7b"),
    ModelSpec("deepseek-r1:7b", "local", 7.6, 128_000, 4.7, "Q4_K_M",
              "reasoning-distilled"),
    ModelSpec("llama3.1:8b", "local", 8.0, 128_000, 4.9, "Q4_K_M",
              "Vision's configured local default"),
    ModelSpec("gemma2:9b", "local", 9.2, 8_192, 5.5, "Q4_K_M"),
    ModelSpec("qwen2.5:14b", "local", 14.8, 128_000, 9.0, "Q4_K_M"),
    ModelSpec("phi4:14b", "local", 14.7, 16_000, 9.1, "Q4_K_M"),
    ModelSpec("llama3.1:70b", "local", 70.6, 128_000, 40.0, "Q4_K_M",
              "workstation-class only"),
)

_BY_NAME = {spec.name: spec for spec in BUILTIN_MODELS}


def get_spec(name: str) -> ModelSpec | None:
    return _BY_NAME.get(name)


def local_models() -> list[ModelSpec]:
    return [s for s in BUILTIN_MODELS if s.provider == "local"]


def cloud_models() -> list[ModelSpec]:
    return [s for s in BUILTIN_MODELS if s.provider == "cloud"]


# -- hardware ---------------------------------------------------------------
def detect_hardware() -> dict[str, Any]:
    """Best-effort picture of this machine. Every field may be missing —
    callers must treat None as 'unknown', never as zero."""
    hw: dict[str, Any] = {
        "platform": platform.system(),
        "machine": platform.machine(),
        "cpu_count": os.cpu_count(),
        "ram_gb": None,
        "gpu_name": None,
        "gpu_vram_gb": None,
    }
    try:  # Linux / POSIX
        pages = os.sysconf("SC_PHYS_PAGES")
        page_size = os.sysconf("SC_PAGE_SIZE")
        hw["ram_gb"] = round(pages * page_size / (1024 ** 3), 1)
    except (ValueError, OSError, AttributeError):
        pass
    try:
        out = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=3,
        )
        if out.returncode == 0 and out.stdout.strip():
            name, _, mem = out.stdout.strip().splitlines()[0].partition(",")
            hw["gpu_name"] = name.strip()
            hw["gpu_vram_gb"] = round(float(mem.strip()) / 1024, 1)
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    return hw


def recommend_local(hw: dict[str, Any], preferred: str | None = None) -> ModelSpec | None:
    """The largest catalog local model this machine can serve.

    Budget = GPU VRAM when a GPU is present (models live in VRAM), else
    60% of system RAM (the OS and everything else need their share).
    The owner's configured model wins whenever it fits — recommendation
    advises, it does not override.
    """
    if hw.get("gpu_vram_gb"):
        budget = float(hw["gpu_vram_gb"])
    elif hw.get("ram_gb"):
        budget = float(hw["ram_gb"]) * 0.6
    else:
        return None
    fitting = [s for s in local_models() if s.vram_gb <= budget]
    if not fitting:
        return None
    if preferred:
        chosen = get_spec(preferred)
        if chosen is not None and chosen in fitting:
            return chosen
    return max(fitting, key=lambda s: s.params_b)
