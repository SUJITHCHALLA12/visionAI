"""Router: the single door every adapter uses.

Order: dedup -> rate limit -> per-conversation serialization -> orchestrator.
Keeps cross-cutting protections out of both adapters and the orchestrator.
"""
from __future__ import annotations

import asyncio
import time
from collections import defaultdict, deque
from typing import Callable

from config import Settings
from core.contracts import BrainResponse, InboundMessage, ResponseStatus, new_trace_id
from core.memory import ConversationStore
from core.orchestrator import Orchestrator


class RateLimiter:
    """Sliding window, per conversation key (in-process; use shared storage if scaled out)."""

    def __init__(self, max_events: int, window_seconds: int, clock: Callable[[], float] = time.monotonic) -> None:
        self.max_events, self.window, self.clock = max_events, window_seconds, clock
        self._events: dict[str, deque[float]] = defaultdict(deque)

    def allow(self, key: str) -> bool:
        now = self.clock()
        q = self._events[key]
        while q and now - q[0] > self.window:
            q.popleft()
        if len(q) >= self.max_events:
            return False
        q.append(now)
        return True


class MessageRouter:
    def __init__(self, orchestrator: Orchestrator, store: ConversationStore, settings: Settings,
                 limiter: RateLimiter | None = None) -> None:
        self.orchestrator = orchestrator
        self.store = store
        self.settings = settings
        self.limiter = limiter or RateLimiter(settings.rate_limit_messages, settings.rate_limit_window_seconds)
        self._locks: dict[str, asyncio.Lock] = defaultdict(asyncio.Lock)

    async def route(self, msg: InboundMessage) -> BrainResponse:
        trace, key = new_trace_id(), msg.conversation_key

        if len(msg.text) > self.settings.max_input_chars:
            self.store.audit(trace, key, "input_rejected", f"length={len(msg.text)}")
            return BrainResponse(
                key, ResponseStatus.DENIED,
                "That message is too long. Please shorten it and try again.", trace,
            )

        claimed = False
        if msg.message_id:
            if not self.store.claim_event(msg.platform.value, key, msg.message_id):
                self.store.audit(trace, key, "duplicate_event", msg.message_id)
                return BrainResponse(key, ResponseStatus.DUPLICATE, "", trace)
            claimed = True

        if not self.limiter.allow(key):
            if claimed:
                self.store.release_event(msg.platform.value, key, msg.message_id)
            self.store.audit(trace, key, "rate_limited")
            return BrainResponse(key, ResponseStatus.RATE_LIMITED,
                                 "You're sending messages too quickly. Please wait a moment.", trace)

        async with self._locks[key]:  # one turn at a time per conversation
            response = await self.orchestrator.handle(msg, trace)

        if response.status == ResponseStatus.ERROR and claimed:
            self.store.release_event(msg.platform.value, key, msg.message_id)  # let provider retry succeed
        return response
