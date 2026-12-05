"""Composition root: wires the shared brain. Every adapter uses build_brain()."""
from __future__ import annotations

import asyncio
import logging
import sys

from config import ConfigError, Settings
from core.llm import LLMClient, create_llm_client
from core.memory import ConversationStore
from core.message_router import MessageRouter
from core.orchestrator import Orchestrator
from core.permissions import PolicyEngine
from core.tool_manager import ToolRegistry, build_default_registry


def build_brain(settings: Settings, llm: LLMClient | None = None,
                store: ConversationStore | None = None,
                registry: ToolRegistry | None = None):
    # Validate required provider configuration before opening a database file.
    llm = llm or create_llm_client(settings)
    store = store or ConversationStore(settings.db_path)
    registry = registry or build_default_registry()
    orchestrator = Orchestrator(llm, store, registry, PolicyEngine(), settings)
    return MessageRouter(orchestrator, store, settings), store, registry


async def amain() -> int:
    from platforms.terminal.cli import run_terminal

    settings = Settings.from_env()
    logging.basicConfig(level=settings.log_level, format="%(asctime)s %(name)s %(levelname)s %(message)s")
    try:
        router, store, registry = build_brain(settings)
    except ConfigError as exc:
        print(f"Configuration error: {exc}")
        return 1
    try:
        await run_terminal(router, store, registry)
    finally:
        store.close()
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(amain()))
