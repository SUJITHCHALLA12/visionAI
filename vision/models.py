"""Hybrid model router — one OpenAI SDK client shape, two homes for models.

Cloud: OpenAI LLM models (paid from Sujith's AI credits, budget-capped).
Local: open-source models behind any OpenAI-compatible endpoint
(Ollama by default). Because both speak the same SDK, routing is just a
choice of client + model name — configuration, not two codebases.

A built-in fake model (VISION_FAKE_MODEL=1) lets the whole brain boot,
route and use tools with no key and no server — for demos and tests.
"""
from __future__ import annotations

import json
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from .config import Settings

try:  # the SDK is the only dependency; degrade gracefully without it
    from openai import OpenAI as _OpenAIClient
except ImportError:  # pragma: no cover
    _OpenAIClient = None  # type: ignore[assignment,misc]

OpenAI: Any = _OpenAIClient


class ModelUnavailable(Exception):
    """Raised when no model route can serve a request."""


# Rough public list prices, USD per 1K tokens: (input, output).
# Used only for budget estimation; unknown models estimate as 0 and say so.
PRICE_USD_PER_1K: dict[str, tuple[float, float]] = {
    "gpt-4o-mini": (0.00015, 0.00060),
    "gpt-4o": (0.00250, 0.01000),
    "gpt-4.1-mini": (0.00040, 0.00160),
    "gpt-4.1": (0.00200, 0.00800),
}


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict[str, Any]


@dataclass
class ChatResult:
    text: str
    provider: str  # "cloud" | "local" | "fake"
    model: str
    tool_calls: list[ToolCall] = field(default_factory=list)
    assistant_message: dict[str, Any] = field(default_factory=dict)
    usage_in: int = 0
    usage_out: int = 0
    cost_inr: float = 0.0


class ModelRouter:
    def __init__(self, settings: Settings,
                 client_factory: Callable[[str], Any] | None = None) -> None:
        self.settings = settings
        self._client_factory = client_factory  # tests inject fakes here
        self._clients: dict[str, Any] = {}
        self._local_probe: tuple[float, bool] | None = None

    # -- clients ----------------------------------------------------------
    def _make_client(self, provider: str) -> Any:
        if self._client_factory is not None:
            return self._client_factory(provider)
        if OpenAI is None:
            raise ModelUnavailable(
                "The openai SDK is not installed. Run: pip install -r requirements.txt"
            )
        if provider == "cloud":
            return OpenAI(api_key=self.settings.openai_api_key, timeout=60.0, max_retries=1)
        return OpenAI(
            base_url=self.settings.local_base_url,
            api_key=self.settings.local_api_key,
            timeout=30.0,
            max_retries=0,
        )

    def _client(self, provider: str) -> Any:
        if provider not in self._clients:
            self._clients[provider] = self._make_client(provider)
        return self._clients[provider]

    # -- availability -------------------------------------------------------
    def cloud_available(self) -> bool:
        if self.settings.fake_model:
            return False
        if self._client_factory is not None:
            return True
        return bool(self.settings.openai_api_key) and OpenAI is not None

    def local_available(self) -> bool:
        if self.settings.fake_model:
            return False
        now = time.monotonic()
        if self._local_probe and now - self._local_probe[0] < 30:
            return self._local_probe[1]
        ok = False
        try:
            client = self._client("local")
            client.models.list()
            ok = True
        except Exception:
            ok = False
        self._local_probe = (now, ok)
        return ok

    def discovered_models(self, provider: str) -> list[str]:
        """Model ids a provider's server actually serves right now.

        Empty on any failure — discovery reports, it never breaks a task.
        """
        if self.settings.fake_model or provider == "fake":
            return ["vision-demo"]
        try:
            resp = self._client(provider).models.list()
            return sorted(str(m.id) for m in resp.data)
        except Exception:
            return []

    # -- routing ------------------------------------------------------------
    def pick_provider(self, route: str = "auto", complexity: str = "simple") -> str:
        if self.settings.fake_model:
            return "fake"
        cloud, local = self.cloud_available(), self.local_available()
        if route == "cloud" and cloud:
            return "cloud"
        if route == "local" and local:
            return "local"
        if route not in ("auto", "cloud", "local"):
            raise ModelUnavailable(f"Unknown route: {route}")
        if complexity == "deep":
            if cloud:
                return "cloud"
            if local:
                return "local"
        else:
            if local:
                return "local"
            if cloud:
                return "cloud"
        raise ModelUnavailable(
            "No model is reachable: set OPENAI_API_KEY for cloud models, or start a "
            "local server (e.g. Ollama) — or run demo mode with VISION_FAKE_MODEL=1."
        )

    # -- chat -----------------------------------------------------------------
    def chat(self, messages: list[dict[str, Any]],
             tools: list[dict[str, Any]] | None = None,
             route: str = "auto", complexity: str = "simple") -> ChatResult:
        provider = self.pick_provider(route, complexity)
        if provider == "fake":
            return self._fake_chat(messages)
        model = self.settings.cloud_model if provider == "cloud" else self.settings.local_model
        client = self._client(provider)
        kwargs: dict[str, Any] = {"model": model, "messages": messages}
        if tools:
            kwargs["tools"] = tools
        try:
            resp = client.chat.completions.create(**kwargs)
        except Exception as exc:
            if tools:  # some local models reject tool definitions — retry plainly
                kwargs.pop("tools", None)
                resp = client.chat.completions.create(**kwargs)
            else:
                raise ModelUnavailable(f"{provider} model call failed: {exc}") from exc
        return self._translate(resp, provider, model)

    def _translate(self, resp: Any, provider: str, model: str) -> ChatResult:
        choice = resp.choices[0]
        message = choice.message
        text = message.content or ""
        calls: list[ToolCall] = []
        raw_calls: list[dict[str, Any]] = []
        for tc in (getattr(message, "tool_calls", None) or []):
            try:
                args = json.loads(tc.function.arguments or "{}")
            except json.JSONDecodeError:
                args = {}
            calls.append(ToolCall(id=tc.id, name=tc.function.name, arguments=args))
            raw_calls.append({
                "id": tc.id, "type": "function",
                "function": {"name": tc.function.name, "arguments": tc.function.arguments or "{}"},
            })
        assistant_message: dict[str, Any] = {"role": "assistant", "content": text or None}
        if raw_calls:
            assistant_message["tool_calls"] = raw_calls
        usage = getattr(resp, "usage", None)
        usage_in = int(getattr(usage, "prompt_tokens", 0) or 0)
        usage_out = int(getattr(usage, "completion_tokens", 0) or 0)
        cost = 0.0
        if provider == "cloud":
            price = PRICE_USD_PER_1K.get(model)
            if price:
                usd = usage_in / 1000 * price[0] + usage_out / 1000 * price[1]
                cost = round(usd * self.settings.usd_inr, 4)
        return ChatResult(
            text=text, provider=provider, model=model, tool_calls=calls,
            assistant_message=assistant_message, usage_in=usage_in,
            usage_out=usage_out, cost_inr=cost,
        )

    # -- demo model -------------------------------------------------------------
    def _fake_chat(self, messages: list[dict[str, Any]]) -> ChatResult:
        last = messages[-1] if messages else {}
        if last.get("role") == "tool":
            text = "Done — that action was carried out and logged. (demo mode)"
            return ChatResult(text=text, provider="fake", model="vision-demo",
                              assistant_message={"role": "assistant", "content": text})
        user_text = ""
        for msg in reversed(messages):
            if msg.get("role") == "user":
                user_text = str(msg.get("content", ""))
                break
        if "remember:" in user_text.lower():
            note = user_text[user_text.lower().index("remember:") + len("remember:"):].strip()
            call = ToolCall(id="demo-1", name="remember_note", arguments={"text": note})
            assistant_message = {
                "role": "assistant", "content": None,
                "tool_calls": [{"id": "demo-1", "type": "function",
                                 "function": {"name": "remember_note",
                                              "arguments": json.dumps({"text": note})}}],
            }
            return ChatResult(text="", provider="fake", model="vision-demo",
                              tool_calls=[call], assistant_message=assistant_message)
        text = ("Demo mode: Vision's brain is wired and routing, but no real model is "
                "connected yet. Set OPENAI_API_KEY or start a local model server, "
                "then ask me again.")
        return ChatResult(text=text, provider="fake", model="vision-demo",
                          assistant_message={"role": "assistant", "content": text})
