"""Vision Core — the orchestrator.

Receives a task from any interface, routes it to a council role, runs
the model + tool loop inside the gates, logs everything, and returns
one coherent answer. The Core holds no skills of its own beyond
routing, memory, budget and judgement.
"""
from __future__ import annotations

import json
from typing import Any

from . import catalog, council
from .chain import ChainResult, run_engineering_tester
from .config import Settings
from .connectors import (
    ConnectorDenied,
    ConnectorRegistry,
    FilesConnector,
    GitHubConnector,
    ShellConnector,
)
from .engines import discover_engines
from .eventlog import EventLog
from .gates import Action, AskFn, Gate
from .layer0 import layer0
from .memory import Memory
from .models import ModelRouter, ModelUnavailable
from .tools import ACTION_BY_TOOL, TOOL_DEFS, ToolRunner

MAX_TOOL_STEPS = 5


class VisionCore:
    def __init__(self, settings: Settings, ask: AskFn | None = None,
                 router: ModelRouter | None = None) -> None:
        settings.ensure_dirs()
        self.settings = settings
        self.memory = Memory(settings.memory_path)
        self.log = EventLog(settings.log_path)
        self.gate = Gate(ask)
        self.router = router or ModelRouter(settings)
        self.tools = ToolRunner(settings, self.memory)
        # Phase 2 connectors (issue #4): manifest-declared actions run
        # through the same approval gate as tools; writes ask first.
        self.connectors = ConnectorRegistry(self.gate)
        self.connectors.register(FilesConnector(settings.sandbox_dir))
        self.connectors.register(ShellConnector(settings.sandbox_dir))
        self.connectors.register(GitHubConnector(token=settings.github_token))
        self.history: list[dict[str, Any]] = []
        self._hardware = catalog.detect_hardware()
        self.log.write("boot", fake=settings.fake_model,
                       cloud_configured=bool(settings.openai_api_key))

    # -- introspection ------------------------------------------------------
    def status(self) -> dict[str, Any]:
        recommended = catalog.recommend_local(self._hardware,
                                              self.settings.local_model)
        return {
            "fake_model": self.settings.fake_model,
            "cloud_available": self.router.cloud_available(),
            "local_available": self.router.local_available(),
            "cloud_model": self.settings.cloud_model,
            "local_model": self.settings.local_model,
            "engines": [e.as_dict() for e in
                        discover_engines(self.settings, self.router)],
            "hardware": self._hardware,
            "recommended_local_model": recommended.name if recommended else None,
            "month_cost_inr": self.log.month_cost_inr(),
            "monthly_cap_inr": self.settings.monthly_cap_inr,
            "killed": self.gate.killed,
            "connectors": self.connectors.manifests(),
            "github_token_configured": bool(self.settings.github_token),
        }

    def run_connector(self, connector: str, action: str, **kwargs: Any) -> Any:
        """Run a connector action through the gates, logged by name only.

        Arguments and credentials are never written to the event log.
        """
        try:
            result = self.connectors.run(connector, action, **kwargs)
        except ConnectorDenied:
            self.log.write("connector_call", connector=connector,
                           action=action, allowed=False)
            raise
        self.log.write("connector_call", connector=connector,
                       action=action, allowed=True)
        return result

    def engineering_tester_chain(self, task: str,
                                 test_argv: list[str] | None = None) -> ChainResult:
        """Engineering builds via Core, Tester verifies with test evidence."""
        result = run_engineering_tester(
            task, lambda t: self.handle(t, role="engineering"),
            self.connectors, test_argv)
        self.log.write("chain", approved=result.approved, verdict=result.verdict)
        return result

    def kill(self) -> None:
        self.gate.kill()
        self.log.write("kill_switch", state="on")

    def resume(self) -> None:
        self.gate.resume()
        self.log.write("kill_switch", state="off")

    # -- the loop -------------------------------------------------------------
    def handle(self, task: str, role: str | None = None) -> str:
        fast = layer0(task, self.memory)
        if fast is not None:
            self.log.write("layer0", text=task[:500])
            return fast
        role = role or council.choose_role(task)
        complexity = council.complexity_of(task)
        self.log.write("task", role=role, complexity=complexity, text=task[:500])

        route = "auto"
        cap = self.settings.monthly_cap_inr
        if cap > 0 and not self.settings.fake_model:
            spent = self.log.month_cost_inr()
            if spent >= cap:
                self.log.write("budget_cap_hit", spent_inr=spent, cap_inr=cap)
                if not self.router.local_available():
                    return (f"Vision is pausing cloud work: the monthly cap of "
                            f"₹{cap:.0f} is reached (₹{spent:.2f} spent) and no local "
                            f"model is reachable. Raise VISION_MONTHLY_CAP_INR or "
                            f"start a local model to continue.")
                route = "local"  # over cap: local models are free, keep working

        messages: list[dict[str, Any]] = [
            {"role": "system",
             "content": council.system_prompt(role, self.memory.context_summary())},
            *self.history[-6:],
            {"role": "user", "content": task},
        ]

        for _ in range(MAX_TOOL_STEPS):
            try:
                result = self.router.chat(messages, tools=TOOL_DEFS,
                                          route=route, complexity=complexity)
            except ModelUnavailable as exc:
                self.log.write("model_unavailable", error=str(exc))
                return f"Vision can't reach a model right now. {exc}"
            self.log.write("model_call", provider=result.provider, model=result.model,
                           usage_in=result.usage_in, usage_out=result.usage_out,
                           cost_inr=result.cost_inr)
            if not result.tool_calls:
                answer = result.text or "(no reply)"
                self.history.append({"role": "user", "content": task})
                self.history.append({"role": "assistant", "content": answer})
                self.log.write("task_done", role=role, provider=result.provider)
                return answer
            messages.append(result.assistant_message)
            for call in result.tool_calls:
                action = ACTION_BY_TOOL.get(call.name, Action.OUTBOUND)
                description = f"{call.name}({json.dumps(call.arguments, ensure_ascii=False)[:200]})"
                allowed = self.gate.check(action, description)
                self.log.write("tool_call", tool=call.name, action=action.value,
                               allowed=allowed)
                output = (self.tools.run(call.name, call.arguments) if allowed
                          else "Denied by the approval gate. Do not retry silently — "
                               "tell Sujith what you wanted to do and why.")
                messages.append({"role": "tool", "tool_call_id": call.id, "content": output})
        self.log.write("task_stalled", role=role)
        return ("Vision stopped after several tool steps without a final answer — "
                "the partial work is in the event log.")
