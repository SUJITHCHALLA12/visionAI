"""Extension seam for the five future AI components.

Their ROLES ARE NOT DEFINED YET, so none are registered and nothing here
assumes a specialty. When a role is defined, implement `Specialist`, register
it, and it appears to the brain as a normal tool named `delegate_<name>`, so
delegation goes through the same validation + permission + confirmation path
as every other tool. The central orchestrator remains the only entity that
answers the user; specialists return results to it.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol

from core.contracts import Platform
from core.permissions import Risk
from core.tool_manager import ToolSpec


@dataclass
class SpecialistRequest:
    task: str                          # what the brain wants done
    conversation_key: str              # for scoping only; specialists get no raw history by default
    context: dict[str, Any] = field(default_factory=dict)  # only what the contract allows


@dataclass
class SpecialistResult:
    ok: bool
    output: Any = None
    error: str = ""


class Specialist(Protocol):
    name: str                          # snake_case, unique
    description: str                   # purpose, as shown to the model
    risk: Risk                         # can it take actions?
    requires_confirmation: bool        # approval requirements
    allowed_platforms: frozenset[Platform] | None

    async def run(self, request: SpecialistRequest) -> SpecialistResult: ...


class SpecialistRegistry:
    def __init__(self) -> None:
        self._specialists: dict[str, Specialist] = {}

    def register(self, specialist: Specialist) -> None:
        if specialist.name in self._specialists:
            raise ValueError(f"specialist '{specialist.name}' already registered")
        self._specialists[specialist.name] = specialist

    def names(self) -> list[str]:
        return sorted(self._specialists)

    def as_tool_specs(self, conversation_key_for_call) -> list[ToolSpec]:
        """Wrap each specialist as a ToolSpec. `conversation_key_for_call` is a
        zero-arg callable returning the active conversation key."""
        specs: list[ToolSpec] = []
        for s in self._specialists.values():
            async def handler(args, _s=s):
                result = await _s.run(SpecialistRequest(
                    task=args["task"], conversation_key=conversation_key_for_call()))
                if not result.ok:
                    raise RuntimeError(result.error or "specialist failed")
                return result.output
            specs.append(ToolSpec(
                name=f"delegate_{s.name}",
                description=s.description,
                parameters={"type": "object",
                            "properties": {"task": {"type": "string"}},
                            "required": ["task"], "additionalProperties": False},
                handler=handler, risk=s.risk,
                requires_confirmation=s.requires_confirmation,
                allowed_platforms=s.allowed_platforms,
            ))
        return specs
