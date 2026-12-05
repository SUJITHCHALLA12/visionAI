"""Shared internal contracts: every adapter translates INTO InboundMessage and
receives BrainResponse. Adapters never see model/tool internals.

Plain dataclasses (stdlib) keep dependencies minimal. Swapping to Pydantic
models later is mechanical because validation lives in __post_init__.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any

MAX_ID_LEN = 128


class Platform(str, Enum):
    TERMINAL = "terminal"
    INSTAGRAM = "instagram"
    TELEGRAM = "telegram"
    WHATSAPP = "whatsapp"


class ContractError(ValueError):
    """Raised when an adapter hands the brain malformed input."""


def new_trace_id() -> str:
    return uuid.uuid4().hex[:12]


def _clean_id(name: str, value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ContractError(f"{name} must be a non-empty string")
    value = value.strip()
    if ":" in value:
        # ':' is the conversation-key separator; allowing it could let two
        # different (platform, user, conversation) triples collide.
        raise ContractError(f"{name} must not contain ':'")
    if len(value) > MAX_ID_LEN or any(ord(c) < 32 for c in value):
        raise ContractError(f"{name} is too long or has control characters")
    return value


@dataclass
class InboundMessage:
    platform: Platform
    user_id: str                    # platform-scoped sender identity
    text: str
    conversation_id: str = "default"
    message_id: str | None = None   # source event id, used for dedup
    received_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: dict[str, Any] = field(default_factory=dict)  # delivery context only, never secrets
    max_text_chars: int = 4000

    def __post_init__(self) -> None:
        self.platform = Platform(self.platform)
        self.user_id = _clean_id("user_id", self.user_id)
        self.conversation_id = _clean_id("conversation_id", self.conversation_id)
        if self.message_id is not None:
            self.message_id = _clean_id("message_id", self.message_id)
        if not isinstance(self.text, str) or not self.text.strip():
            raise ContractError("text must be a non-empty string")
        self.text = self.text.strip()
        if len(self.text) > self.max_text_chars:
            raise ContractError(f"text exceeds {self.max_text_chars} characters")

    @property
    def conversation_key(self) -> str:
        """platform:user_id:conversation_id (the isolation boundary)."""
        return f"{self.platform.value}:{self.user_id}:{self.conversation_id}"


class ResponseStatus(str, Enum):
    OK = "ok"
    CONFIRMATION_REQUIRED = "confirmation_required"
    DUPLICATE = "duplicate"
    RATE_LIMITED = "rate_limited"
    DENIED = "denied"
    ERROR = "error"


class ToolOutcome(str, Enum):
    EXECUTED = "executed"
    FAILED = "failed"
    DENIED = "denied"
    INVALID_ARGUMENTS = "invalid_arguments"
    AWAITING_CONFIRMATION = "awaiting_confirmation"


@dataclass
class ToolCallRecord:
    name: str
    outcome: ToolOutcome
    detail: str = ""


@dataclass
class BrainResponse:
    """Generated text is NOT the same as delivered text: the adapter owns
    delivery and must report its own delivery outcome."""
    conversation_key: str
    status: ResponseStatus
    text: str
    trace_id: str
    tool_calls: list[ToolCallRecord] = field(default_factory=list)

    @property
    def should_deliver(self) -> bool:
        return self.status != ResponseStatus.DUPLICATE and bool(self.text)
