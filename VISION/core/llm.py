"""Provider adapters behind one provider-neutral VISION LLM interface.

OpenAI uses its Responses API, Anthropic uses its Messages API, and Groq,
NVIDIA NIM, plus custom compatible services use OpenAI Chat Completions.
All providers receive the same bounded conversation and tool policy from the
central orchestrator. Provider errors never trigger an automatic fallback.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Protocol

from config import ConfigError, Settings


@dataclass
class LLMToolCall:
    call_id: str
    name: str
    arguments_json: str


@dataclass
class LLMTurn:
    text: str = ""
    tool_calls: list[LLMToolCall] = field(default_factory=list)
    # Some APIs (notably OpenAI Responses) require their complete output items
    # to be replayed when continuing a stateless tool loop.
    continuation_items: list[dict[str, Any]] = field(default_factory=list)


class LLMClient(Protocol):
    async def generate(
        self,
        *,
        instructions: str,
        input_items: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> LLMTurn: ...


def _read_tool_call(item: Any) -> LLMToolCall:
    arguments = getattr(item, "arguments", "{}")
    if not isinstance(arguments, str):
        arguments = json.dumps(arguments, ensure_ascii=False)
    return LLMToolCall(
        call_id=getattr(item, "call_id", getattr(item, "id", "")),
        name=getattr(item, "name", ""),
        arguments_json=arguments,
    )


def _responses_tools_to_chat(tools: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {
            "type": "function",
            "function": {
                "name": tool["name"],
                "description": tool.get("description", ""),
                "parameters": tool.get("parameters", {"type": "object"}),
            },
        }
        for tool in tools
    ]


def _items_to_chat_messages(
    instructions: str, input_items: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    messages: list[dict[str, Any]] = [{"role": "system", "content": instructions}]
    index = 0
    while index < len(input_items):
        item = input_items[index]
        item_type = item.get("type")
        if item_type == "function_call":
            calls = []
            while index < len(input_items) and input_items[index].get("type") == "function_call":
                call = input_items[index]
                calls.append({
                    "id": call["call_id"],
                    "type": "function",
                    "function": {"name": call["name"], "arguments": call["arguments"]},
                })
                index += 1
            messages.append({"role": "assistant", "tool_calls": calls})
            continue
        if item_type == "function_call_output":
            messages.append({
                "role": "tool",
                "tool_call_id": item["call_id"],
                "content": item.get("output", ""),
            })
        elif item_type in {"reasoning", "message"}:
            # Responses API state items are provider-specific; Chat Completions
            # only needs the user/tool transcript and has no equivalent item.
            pass
        elif item.get("role") in {"user", "assistant"}:
            messages.append({"role": item["role"], "content": item.get("content", "")})
        else:
            raise ValueError(f"Unsupported internal LLM input item: {item_type!r}")
        index += 1
    return messages


def _items_to_anthropic_messages(
    input_items: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    messages: list[dict[str, Any]] = []
    index = 0
    while index < len(input_items):
        item = input_items[index]
        item_type = item.get("type")
        if item_type == "function_call":
            blocks = []
            while index < len(input_items) and input_items[index].get("type") == "function_call":
                call = input_items[index]
                try:
                    arguments = json.loads(call["arguments"] or "{}")
                except json.JSONDecodeError:
                    arguments = {}
                blocks.append({
                    "type": "tool_use", "id": call["call_id"],
                    "name": call["name"], "input": arguments,
                })
                index += 1
            messages.append({"role": "assistant", "content": blocks})
            continue
        if item_type == "function_call_output":
            blocks = []
            while index < len(input_items) and input_items[index].get("type") == "function_call_output":
                output = input_items[index]
                blocks.append({
                    "type": "tool_result", "tool_use_id": output["call_id"],
                    "content": output.get("output", ""),
                })
                index += 1
            messages.append({"role": "user", "content": blocks})
            continue
        if item.get("role") in {"user", "assistant"}:
            messages.append({"role": item["role"], "content": item.get("content", "")})
        else:
            raise ValueError(f"Unsupported internal LLM input item: {item_type!r}")
        index += 1
    return messages


def _anthropic_tools(tools: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {
            "name": tool["name"],
            "description": tool.get("description", ""),
            "input_schema": tool.get("parameters", {"type": "object"}),
        }
        for tool in tools
    ]


def create_llm_client(settings: Settings) -> LLMClient:
    """Create exactly the configured provider; never silently switch providers."""
    if settings.llm_provider == "openai":
        return OpenAIResponsesClient(settings)
    if settings.llm_provider == "anthropic":
        return AnthropicMessagesClient(settings)
    if settings.llm_provider in {"groq", "nvidia", "openai_compatible"}:
        base_url = settings.llm_base_url or {
            "groq": "https://api.groq.com/openai/v1",
            "nvidia": "https://integrate.api.nvidia.com/v1",
        }.get(settings.llm_provider)
        if not base_url:
            raise ConfigError("LLM_BASE_URL is required for openai_compatible")
        return OpenAICompatibleChatClient(settings, base_url)
    raise ConfigError(f"Unsupported LLM_PROVIDER: {settings.llm_provider}")


class OpenAIResponsesClient:
    """Native OpenAI adapter using the official async Responses API client."""

    def __init__(self, settings: Settings, client: Any | None = None) -> None:
        api_key, self._model = settings.require_llm()
        if client is None:
            from openai import AsyncOpenAI

            client = AsyncOpenAI(
                api_key=api_key,
                timeout=settings.llm_timeout_seconds,
                max_retries=settings.llm_max_retries,
            )
        self._client = client

    async def generate(
        self,
        *,
        instructions: str,
        input_items: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> LLMTurn:
        kwargs: dict[str, Any] = {
            "model": self._model,
            "instructions": instructions,
            "input": input_items,
        }
        if tools:
            kwargs["tools"] = tools
        response = await self._client.responses.create(**kwargs)
        calls = [
            _read_tool_call(item)
            for item in response.output
            if getattr(item, "type", None) == "function_call"
        ]
        replay = [
            item.model_dump(exclude_none=True)
            if hasattr(item, "model_dump") else vars(item)
            for item in response.output
        ]
        return LLMTurn(text=response.output_text or "", tool_calls=calls, continuation_items=replay)


class OpenAICompatibleChatClient:
    """Adapter for Groq, NVIDIA NIM, and other OpenAI Chat Completions APIs."""

    def __init__(self, settings: Settings, base_url: str, client: Any | None = None) -> None:
        api_key, self._model = settings.require_llm()
        if client is None:
            from openai import AsyncOpenAI

            client = AsyncOpenAI(
                api_key=api_key,
                base_url=base_url,
                timeout=settings.llm_timeout_seconds,
                max_retries=settings.llm_max_retries,
            )
        self._client = client

    async def generate(
        self,
        *,
        instructions: str,
        input_items: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> LLMTurn:
        kwargs: dict[str, Any] = {
            "model": self._model,
            "messages": _items_to_chat_messages(instructions, input_items),
        }
        if tools:
            kwargs["tools"] = _responses_tools_to_chat(tools)
        response = await self._client.chat.completions.create(**kwargs)
        if not response.choices:
            return LLMTurn()
        message = response.choices[0].message
        calls = []
        for call in (getattr(message, "tool_calls", None) or []):
            arguments = call.function.arguments
            if not isinstance(arguments, str):
                arguments = json.dumps(arguments, ensure_ascii=False)
            calls.append(LLMToolCall(call.id, call.function.name, arguments))
        return LLMTurn(text=getattr(message, "content", None) or "", tool_calls=calls)


class AnthropicMessagesClient:
    """Adapter for Anthropic's native Messages API and tool-use format."""

    def __init__(self, settings: Settings, client: Any | None = None) -> None:
        api_key, self._model = settings.require_llm()
        self._max_tokens = settings.llm_max_output_tokens
        if client is None:
            from anthropic import AsyncAnthropic

            client = AsyncAnthropic(
                api_key=api_key,
                timeout=settings.llm_timeout_seconds,
                max_retries=settings.llm_max_retries,
            )
        self._client = client

    async def generate(
        self,
        *,
        instructions: str,
        input_items: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> LLMTurn:
        kwargs: dict[str, Any] = {
            "model": self._model,
            "max_tokens": self._max_tokens,
            "system": instructions,
            "messages": _items_to_anthropic_messages(input_items),
        }
        if tools:
            kwargs["tools"] = _anthropic_tools(tools)
        response = await self._client.messages.create(**kwargs)
        text_parts: list[str] = []
        calls: list[LLMToolCall] = []
        for block in response.content:
            if getattr(block, "type", None) == "text":
                text_parts.append(getattr(block, "text", ""))
            elif getattr(block, "type", None) == "tool_use":
                calls.append(LLMToolCall(
                    call_id=block.id,
                    name=block.name,
                    arguments_json=json.dumps(block.input, ensure_ascii=False),
                ))
        return LLMTurn(text="".join(text_parts), tool_calls=calls)
