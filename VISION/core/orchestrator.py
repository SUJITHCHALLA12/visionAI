"""The central VISION orchestrator: the ONE reasoning loop for every interface.

handle(message) -> BrainResponse
  1. confirmation commands (CONFIRM/CANCEL <code>) are handled deterministically,
     never by the model
  2. load ONLY this conversation's history
  3. model turn; if it proposes tools: validate -> policy -> (confirm) -> run
  4. feed results back; bounded rounds
  5. persist the exchange, audit, return an honest response

Adapters, SQL, MCP transport and platform parsing live elsewhere.
"""
from __future__ import annotations

import json
import logging
import re
import secrets
from typing import Any

from config import Settings
from core.contracts import (
    BrainResponse, InboundMessage, ResponseStatus, ToolCallRecord, ToolOutcome, new_trace_id,
)
from core.llm import LLMClient, LLMToolCall
from core.memory import ConversationStore
from core.permissions import PolicyEngine, Verdict
from core.prompts import build_instructions
from core.tool_manager import ToolRegistry, ToolSpec, validate_arguments

log = logging.getLogger("vision.orchestrator")

CONFIRM_RE = re.compile(r"^\s*(confirm|cancel)\s+([A-Fa-f0-9]{16})\s*$", re.IGNORECASE)
SAFE_ERROR_TEXT = "Sorry, something went wrong on my side and I couldn't complete that. Please try again."


class Orchestrator:
    def __init__(
        self,
        llm: LLMClient,
        store: ConversationStore,
        registry: ToolRegistry,
        policy: PolicyEngine,
        settings: Settings,
    ) -> None:
        self.llm = llm
        self.store = store
        self.registry = registry
        self.policy = policy
        self.settings = settings

    # ------------------------------------------------------------------ API
    async def handle(self, msg: InboundMessage, trace_id: str | None = None) -> BrainResponse:
        trace = trace_id or new_trace_id()
        key = msg.conversation_key
        self.store.audit(trace, key, "message_received", f"platform={msg.platform.value}")
        try:
            match = CONFIRM_RE.match(msg.text)
            if match:
                return await self._handle_confirmation(msg, trace, match.group(1).lower(), match.group(2).upper())
            return await self._handle_chat(msg, trace)
        except Exception as exc:
            log.error("[%s] orchestrator failure: %s", trace, type(exc).__name__)
            self.store.audit(trace, key, "error", type(exc).__name__)
            return BrainResponse(key, ResponseStatus.ERROR, SAFE_ERROR_TEXT, trace)

    # ----------------------------------------------------------------- chat
    async def _handle_chat(self, msg: InboundMessage, trace: str) -> BrainResponse:
        key = msg.conversation_key
        s = self.settings
        history = self.store.recent(key, s.history_messages)
        input_items: list[dict[str, Any]] = [*history, {"role": "user", "content": msg.text}]
        instructions = build_instructions(msg.platform.value)
        tools = self.registry.model_specs()
        records: list[ToolCallRecord] = []

        for round_no in range(s.max_tool_rounds + 1):
            turn = await self.llm.generate(
                instructions=instructions, input_items=input_items,
                tools=tools,
            )
            if not turn.tool_calls:
                text = turn.text.strip() or "I don't have a response for that."
                return self._finish(msg, trace, ResponseStatus.OK, text, records)
            if round_no >= s.max_tool_rounds:
                break  # model keeps asking for tools; stop rather than loop forever

            call_items = [
                {
                    "type": "function_call",
                    "call_id": call.call_id,
                    "name": call.name,
                    "arguments": call.arguments_json,
                }
                for call in turn.tool_calls
            ]
            outputs: list[dict[str, Any]] = []
            for call in turn.tool_calls:
                output_text, pending_text = await self._run_tool_call(call, msg, trace, records)
                if pending_text is not None:
                    return self._finish(msg, trace, ResponseStatus.CONFIRMATION_REQUIRED, pending_text, records)
                outputs.append({"type": "function_call_output", "call_id": call.call_id, "output": output_text})
            # Replay complete provider response items when required (OpenAI
            # Responses reasoning/tool items), otherwise use the normalized
            # calls. Adapters translate the transcript to their native shape.
            input_items.extend(turn.continuation_items or call_items)
            input_items.extend(outputs)

        self.store.audit(trace, key, "tool_round_limit")
        return self._finish(
            msg, trace, ResponseStatus.ERROR,
            "I couldn't finish that: it needed too many tool steps. Please try a simpler request.", records,
        )

    async def _run_tool_call(
        self, call: LLMToolCall, msg: InboundMessage, trace: str, records: list[ToolCallRecord],
    ) -> tuple[str, str | None]:
        """Returns (output JSON for the model, confirmation prompt or None)."""
        key = msg.conversation_key
        spec = self.registry.get(call.name)

        decision = self.policy.decide(spec, msg.platform)
        if decision.verdict == Verdict.DENY:
            records.append(ToolCallRecord(call.name, ToolOutcome.DENIED, decision.reason))
            self.store.audit(trace, key, "tool_denied", f"{call.name}: {decision.reason}")
            return self._tool_output(False, error=f"denied: {decision.reason}"), None

        try:
            args = json.loads(call.arguments_json or "{}")
        except json.JSONDecodeError:
            records.append(ToolCallRecord(call.name, ToolOutcome.INVALID_ARGUMENTS, "bad JSON"))
            return self._tool_output(False, error="arguments were not valid JSON"), None
        errors = validate_arguments(spec.parameters, args)
        if errors:
            records.append(ToolCallRecord(call.name, ToolOutcome.INVALID_ARGUMENTS, "; ".join(errors)))
            self.store.audit(trace, key, "tool_invalid_args", call.name)
            return self._tool_output(False, error="invalid arguments: " + "; ".join(errors)), None

        if decision.verdict == Verdict.CONFIRM:
            code = secrets.token_hex(8).upper()
            self.store.create_pending(key, code, spec.name, args, self.settings.confirmation_ttl_seconds)
            records.append(ToolCallRecord(call.name, ToolOutcome.AWAITING_CONFIRMATION, code))
            self.store.audit(trace, key, "confirmation_requested", f"{call.name} code={code}")
            shown = json.dumps(args, ensure_ascii=False)[:300]
            return "", (
                f"I need your confirmation before running '{spec.name}' with {shown}.\n"
                f"Reply CONFIRM {code} to approve or CANCEL {code} to reject. "
                f"Nothing has been executed yet."
            )

        return await self._execute(spec, args, trace, key, records), None

    async def _execute(self, spec: ToolSpec, args: dict, trace: str, key: str,
                       records: list[ToolCallRecord]) -> str:
        result = await self.registry.execute(spec, args, self.settings.tool_timeout_seconds)
        outcome = ToolOutcome.EXECUTED if result.ok else ToolOutcome.FAILED
        records.append(ToolCallRecord(spec.name, outcome, result.error))
        self.store.audit(trace, key, f"tool_{outcome.value}", spec.name)
        return self._tool_output(result.ok, output=result.output, error=result.error)

    def _tool_output(self, ok: bool, output: Any = None, error: str = "") -> str:
        payload = {"ok": ok, "result": output} if ok else {"ok": False, "error": error}
        text = json.dumps(payload, default=str, ensure_ascii=False)
        limit = self.settings.max_tool_output_chars
        if len(text) > limit:  # bound untrusted tool output before it reaches the model
            text = json.dumps({"ok": ok, "truncated": True, "result": text[:limit]})
        return text

    # --------------------------------------------------------- confirmation
    async def _handle_confirmation(self, msg: InboundMessage, trace: str, verb: str, code: str) -> BrainResponse:
        key = msg.conversation_key
        records: list[ToolCallRecord] = []
        # pop_pending is scoped to this conversation key: no cross-user approval.
        pending = self.store.pop_pending(key, code)
        if pending is None:
            self.store.audit(trace, key, "confirmation_not_found", code)
            return BrainResponse(
                key, ResponseStatus.DENIED,
                "There's no pending action with that code (it may have expired or already been used).", trace)

        if verb == "cancel":
            self.store.audit(trace, key, "confirmation_cancelled", pending.tool_name)
            return self._finish(msg, trace, ResponseStatus.OK,
                                f"Cancelled. '{pending.tool_name}' was not executed.", records)

        spec = self.registry.get(pending.tool_name)
        decision = self.policy.decide(spec, msg.platform, confirmed=True)
        if decision.verdict != Verdict.ALLOW:
            return self._finish(msg, trace, ResponseStatus.DENIED,
                                f"Not allowed: {decision.reason}.", records)
        errors = validate_arguments(spec.parameters, pending.arguments)  # re-validate before running
        if errors:
            return self._finish(msg, trace, ResponseStatus.ERROR, "The stored action was invalid; not executed.", records)

        self.store.audit(trace, key, "confirmation_approved", pending.tool_name)
        result_json = await self._execute(spec, pending.arguments, trace, key, records)
        ok = records[-1].outcome == ToolOutcome.EXECUTED
        # Deterministic, truthful wording derived from the real tool result (not model text).
        text = (f"Done: '{spec.name}' ran successfully. Result: {result_json[:500]}" if ok
                else f"'{spec.name}' failed: {records[-1].detail}. It was not completed.")
        return self._finish(msg, trace, ResponseStatus.OK if ok else ResponseStatus.ERROR, text, records)

    # --------------------------------------------------------------- finish
    def _finish(self, msg: InboundMessage, trace: str, status: ResponseStatus,
                text: str, records: list[ToolCallRecord]) -> BrainResponse:
        key = msg.conversation_key
        if status != ResponseStatus.ERROR:  # don't persist failed exchanges
            self.store.append(key, "user", msg.text)
            self.store.append(key, "assistant", text)
        self.store.audit(trace, key, "response_ready", status.value)
        return BrainResponse(key, status, text, trace, records)
