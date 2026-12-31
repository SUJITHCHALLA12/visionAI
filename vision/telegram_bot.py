"""Telegram interface — Vision's pocket front door (plan Phase 3).

Official Bot API only, stdlib HTTP, long polling. Security rules:
- Only allowlisted chat ids may talk to the brain; everyone else is
  ignored silently (no reply, no task, logged by chat id only).
- The bot never approves its own gated actions: the Core it wraps is
  created headless, so shell/outbound tools fail closed. Approval by
  tap is a later slice; /kill and /resume work from the phone.
- Token comes from the caller (env/vault via config), never from code.
"""
from __future__ import annotations

import json
import urllib.request
from collections.abc import Callable
from typing import Any

API = "https://api.telegram.org/bot{token}/{method}"
MAX_MESSAGE = 4096


class TelegramError(RuntimeError):
    pass


def _default_http(url: str, payload: dict[str, Any]) -> dict[str, Any]:
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=65) as resp:  # noqa: S310
        return json.loads(resp.read().decode())


class TelegramBot:
    """Thin skin over VisionCore: same memory, same gates, same log."""

    def __init__(self, core: Any, token: str, allowed_chat_ids: set[int],
                 http: Callable[[str, dict[str, Any]], dict[str, Any]] | None = None) -> None:
        if not token:
            raise TelegramError("TELEGRAM_BOT_TOKEN is not configured.")
        if not allowed_chat_ids:
            raise TelegramError(
                "VISION_TELEGRAM_CHAT_IDS is empty — refusing to run an "
                "open bot. Set it to your own chat id.")
        self.core = core
        self.token = token
        self.allowed = allowed_chat_ids
        self.http = http or _default_http
        self.offset = 0

    def _call(self, method: str, **payload: Any) -> dict[str, Any]:
        result = self.http(API.format(token=self.token, method=method), payload)
        if not result.get("ok"):
            raise TelegramError(f"Telegram {method} failed: "
                                f"{result.get('description', 'unknown error')}")
        return result

    def send(self, chat_id: int, text: str) -> None:
        for i in range(0, max(len(text), 1), MAX_MESSAGE):
            self._call("sendMessage", chat_id=chat_id,
                       text=text[i:i + MAX_MESSAGE] or "(no reply)")

    def handle_update(self, update: dict[str, Any]) -> bool:
        """Process one update. Returns True if it was acted on."""
        message = update.get("message") or {}
        chat_id = (message.get("chat") or {}).get("id")
        text = str(message.get("text") or "").strip()
        if chat_id is None or not text:
            return False
        if chat_id not in self.allowed:
            self.core.log.write("telegram_rejected", chat_id=chat_id)
            return False
        self.core.log.write("telegram_task", chat_id=chat_id, text=text[:500])
        if text == "/kill":
            self.core.kill()
            reply = "Kill switch ON — all non-read actions are blocked."
        elif text == "/resume":
            self.core.resume()
            reply = "Kill switch OFF."
        elif text == "/status":
            s = self.core.status()
            reply = (f"Vision online · cloud "
                     f"{'ready' if s['cloud_available'] else 'off'} · local "
                     f"{'ready' if s['local_available'] else 'off'} · "
                     f"spend ₹{s['month_cost_inr']:.2f}/₹{s['monthly_cap_inr']:.0f} · "
                     f"killed={s['killed']}")
        elif text == "/digest":
            from .hardening import daily_digest
            reply = daily_digest(self.core.log.read_all())
        elif text in ("/start", "/help"):
            reply = ("Vision here. Send a task, or /status /digest "
                     "/kill /resume.")
        else:
            reply = self.core.handle(text)
        self.send(chat_id, reply)
        return True

    def poll_once(self, timeout: int = 30) -> int:
        result = self._call("getUpdates", offset=self.offset, timeout=timeout,
                            allowed_updates=["message"])
        acted = 0
        for update in result.get("result", []):
            self.offset = max(self.offset, int(update["update_id"]) + 1)
            acted += bool(self.handle_update(update))
        return acted

    def run(self) -> None:  # pragma: no cover - live loop
        print("Vision Telegram bot polling (Ctrl-C to stop)")
        try:
            while True:
                self.poll_once()
        except KeyboardInterrupt:
            pass


def parse_chat_ids(raw: str) -> set[int]:
    ids: set[int] = set()
    for part in raw.replace(";", ",").split(","):
        part = part.strip()
        if part:
            ids.add(int(part))
    return ids
