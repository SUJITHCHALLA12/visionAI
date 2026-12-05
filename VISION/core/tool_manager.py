"""Tool registry: the single place tools are described, validated and run.

MCP seam: an MCP client manager (Phase 2) implements ToolProvider and its
discovered tools are wrapped as ToolSpec. The orchestrator never knows whether
a tool is local or MCP-backed, and permissions apply identically to both.
"""
from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable, Protocol

from core.contracts import Platform
from core.permissions import Risk

log = logging.getLogger("vision.tools")

Handler = Callable[[dict[str, Any]], Awaitable[Any]]


@dataclass
class ToolSpec:
    name: str
    description: str
    parameters: dict[str, Any]          # JSON Schema (type: object)
    handler: Handler
    risk: Risk = Risk.READ
    requires_confirmation: bool = False
    bulk: bool = False
    allowed_platforms: frozenset[Platform] | None = None  # None = all


@dataclass
class ToolResult:
    ok: bool
    output: Any = None
    error: str = ""


class ToolProvider(Protocol):
    """Implemented later by the MCP client manager."""
    async def list_tools(self) -> list[ToolSpec]: ...


_TYPES: dict[str, Any] = {
    "string": str, "integer": int, "number": (int, float),
    "boolean": bool, "object": dict, "array": list,
}


def validate_arguments(schema: dict[str, Any], args: Any) -> list[str]:
    """Small JSON-Schema subset: type, required, enum, additionalProperties=false."""
    if not isinstance(args, dict):
        return ["arguments must be a JSON object"]
    errors: list[str] = []
    props = schema.get("properties", {})
    for name in schema.get("required", []):
        if name not in args:
            errors.append(f"missing required argument '{name}'")
    if schema.get("additionalProperties") is False:
        for name in args:
            if name not in props:
                errors.append(f"unexpected argument '{name}'")
    for name, value in args.items():
        prop = props.get(name)
        if not prop:
            continue
        expected = prop.get("type")
        if expected in _TYPES:
            ok = isinstance(value, _TYPES[expected])
            if expected in ("integer", "number") and isinstance(value, bool):
                ok = False
            if not ok:
                errors.append(f"argument '{name}' must be {expected}")
                continue
        if "enum" in prop and value not in prop["enum"]:
            errors.append(f"argument '{name}' must be one of {prop['enum']}")
    return errors


async def _get_current_time(_: dict[str, Any]) -> dict[str, str]:
    return {"utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, ToolSpec] = {}

    def register(self, spec: ToolSpec) -> None:
        if spec.name in self._tools:
            raise ValueError(f"tool '{spec.name}' already registered")
        if spec.parameters.get("type") != "object":
            raise ValueError("tool parameters must be a JSON Schema object")
        self._tools[spec.name] = spec

    async def load_provider(self, provider: ToolProvider) -> int:
        specs = await provider.list_tools()
        for spec in specs:
            self.register(spec)
        return len(specs)

    def get(self, name: str) -> ToolSpec | None:
        return self._tools.get(name)

    def names(self) -> list[str]:
        return sorted(self._tools)

    def model_specs(self) -> list[dict[str, Any]]:
        """Tool definitions in OpenAI Responses API function format."""
        return [
            {"type": "function", "name": t.name, "description": t.description,
             "parameters": t.parameters}
            for t in self._tools.values()
        ]

    async def execute(self, spec: ToolSpec, args: dict[str, Any], timeout: float) -> ToolResult:
        try:
            output = await asyncio.wait_for(spec.handler(args), timeout=timeout)
            return ToolResult(ok=True, output=output)
        except asyncio.TimeoutError:
            return ToolResult(ok=False, error=f"tool timed out after {timeout}s")
        except Exception as exc:  # tool failures must never crash the brain
            log.error("tool %s failed: %s", spec.name, type(exc).__name__)
            # Provider exception text may contain credentials or private data.
            return ToolResult(ok=False, error=type(exc).__name__)


def build_default_registry() -> ToolRegistry:
    registry = ToolRegistry()
    registry.register(ToolSpec(
        name="get_current_time",
        description="Get the current date and time in UTC.",
        parameters={"type": "object", "properties": {}, "additionalProperties": False},
        handler=_get_current_time,
        risk=Risk.READ,
    ))
    return registry
