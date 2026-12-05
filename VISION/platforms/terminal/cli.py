"""Terminal adapter: reads a line, normalizes it, calls the router, prints the reply.
No AI logic lives here."""
from __future__ import annotations

import asyncio
import getpass

from core.contracts import ContractError, InboundMessage, Platform, ResponseStatus
from core.memory import ConversationStore
from core.message_router import MessageRouter
from core.tool_manager import ToolRegistry

BANNER = "=" * 46 + "\n  VISION - Central Brain (terminal)\n" + "=" * 46
HELP = ("Commands:\n  /help     show this help\n  /tools    list registered tools\n"
        "  /history  show recent conversation\n  /clear    delete this conversation's history\n"
        "  /exit     quit\nTo approve a held action reply: CONFIRM <code> (or CANCEL <code>).")


async def run_terminal(router: MessageRouter, store: ConversationStore, registry: ToolRegistry,
                       user_id: str | None = None) -> None:
    user = user_id or getpass.getuser().replace(":", "_")
    conversation_key = f"terminal:{user}:default"
    print(BANNER)
    print("Type /help for commands.\n")
    while True:
        try:
            line = (await asyncio.to_thread(input, "You: ")).strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye.")
            return
        if not line:
            continue
        cmd = line.lower()
        if cmd in ("/exit", "/quit", "exit", "quit"):
            print("Goodbye.")
            return
        if cmd == "/help":
            print(HELP + "\n"); continue
        if cmd == "/tools":
            print("Tools: " + (", ".join(registry.names()) or "(none)") + "\n"); continue
        if cmd == "/history":
            for m in store.recent(conversation_key, 20):
                print(f"  {m['role']:>9}: {m['content'][:200]}")
            print(); continue
        if cmd == "/clear":
            print(f"Deleted {store.clear(conversation_key)} stored messages.\n"); continue

        try:
            msg = InboundMessage(platform=Platform.TERMINAL, user_id=user, text=line)
        except ContractError as exc:
            print(f"Input rejected: {exc}\n"); continue
        response = await router.route(msg)
        label = "VISION" if response.status in (ResponseStatus.OK, ResponseStatus.CONFIRMATION_REQUIRED) else "VISION!"
        print(f"\n{label}: {response.text}\n")
