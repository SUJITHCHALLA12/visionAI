# Message Flow and Contracts

The shared brain needs a stable internal message shape so each platform can translate its own payload once at the boundary.

## Inbound request concept

An internal request should carry only the information required to process and safely answer a message:

- `platform`: source interface, such as `terminal` or `telegram`.
- `user_id`: platform-scoped sender identity; do not assume IDs are globally unique.
- `conversation_id`: the platform conversation/thread identifier when available.
- `message_id`: source event/message identifier for deduplication.
- `text` or supported content: validated message content.
- `received_at`: event time if supplied or safely recorded by the adapter.
- `metadata`: narrowly scoped platform context needed for delivery or policy.

This is a conceptual contract, not an existing schema in the repository. Keep credentials and raw secrets out of it. Treat incoming platform data as untrusted.

## Flow

1. Adapter receives a terminal input, bot update, or verified webhook event.
2. Adapter validates its platform payload and normalizes it.
3. Router derives an isolated conversation key and dispatches the request.
4. Orchestrator loads permitted context and coordinates reasoning and tools.
5. Orchestrator returns a shared response object, including status and safe delivery metadata where necessary.
6. Adapter translates and delivers the response; it reports delivery outcome rather than inventing success.

## Response concept

The shared response should distinguish generated text from action/delivery status. An AI answer being generated does not mean the platform accepted it. Preserve a trace/correlation identifier for diagnostics without logging private message content by default.

Related: [[00 - VISION Central Brain]], [[02 - Central Orchestrator]], [[06 - Platform Adapters]], [[05 - Tools, MCP, and Permissions]].
