# VISION Central Brain

## Purpose

VISION has one shared intelligence system behind every interface. Terminal, Instagram, Telegram, and WhatsApp are ways to reach it; they do not each own a separate AI brain. This note is the architecture entry point and the root of the Obsidian graph.

The conversation handoff is a plan and starter-code record. It explicitly says the terminal MVP has not been confirmed as run, and the MCP and social integrations are not connected. The architecture below is a target design, not a claim about existing implementation.

## Central principle

Keep platform-specific transport at the edge. Convert each incoming message into a common internal request, route it to the shared orchestrator, and return a common response for the adapter to deliver. The brain should not need to know Telegram's update format or Instagram's webhook payload to reason about a user's request.

## System graph

```mermaid
flowchart TD
    T[Terminal adapter] --> N[Normalize and validate]
    I[Instagram adapter] --> N
    TG[Telegram adapter] --> N
    W[WhatsApp adapter] --> N
    N --> R[Message router]
    R --> O[Central orchestrator]
    O <--> C[Conversation context and memory]
    O --> L[Provider-neutral LLM interface]
    L --> P[Tool and action policy]
    P -->|approved tool request| M[MCP client and tool registry]
    M --> X[External services and APIs]
    X --> M
    M --> O
    L --> O
    O --> S[Shared response]
    S --> T
    S --> I
    S --> TG
    S --> W
    O -. future specialists, roles TBD .-> F[Five future AI components]
```

## Notes in this graph

- [[01 - Message Flow and Contracts]] — normalized input, routing, and response shape.
- [[02 - Central Orchestrator]] — the central control point and request lifecycle.
- [[03 - Context and Memory]] — isolated conversation context and persistence boundaries.
- [[04 - Reasoning and Model Layer]] — model call responsibilities and replaceable provider boundary.
- [[05 - Tools, MCP, and Permissions]] — controlled external actions and tool results.
- [[06 - Platform Adapters]] — transport-specific responsibilities and shared brain boundary.
- [[07 - Future AI Components]] — extension seam for five later AIs without guessing their jobs.
- [[08 - Decisions and Build Sequence]] — decisions grounded in the handoff and an incremental path.
- [[09 - Implementation Verification]] — what exists, what was checked, and what remains unverified.

## Brain responsibilities

The central system owns request orchestration, context selection, model interaction, tool decision flow, error handling, and consistent response production. It should be possible to improve these shared capabilities once and have every connected interface benefit.

It does not own platform authentication or delivery details. Adapters own those. Provider adapters translate a shared tool-call contract to the provider's native format: OpenAI Responses, Anthropic Messages, or OpenAI-compatible Chat Completions. It must not pretend a tool action succeeded: success is based on the tool or platform result. Sensitive actions need authorization and, where appropriate, explicit confirmation.

## Design constraints from the handoff

- Conversation identity must isolate platform and user, using a key shaped like `platform:user_id:conversation_id`.
- Never share history across users or accidentally across platforms.
- Use official platform APIs; MCP does not grant platform access by itself.
- Keep secrets out of source and logs; validate inputs and verify webhooks where applicable.
- Keep the provider and model configurable. Do not assume a model ID is available across providers.
- Treat integrations as incomplete until credentials, configuration, and relevant tests demonstrate them.

## Current status

**Central-brain foundation implemented; offline tests pass.** The Python project includes shared contracts, routing, orchestration, SQLite conversation history, a policy-checked local tool registry, a terminal adapter, a provider-neutral LLM interface, and an extension seam for future specialists. Live provider requests, MCP, and all social interfaces remain unverified or unimplemented. See [[09 - Implementation Verification]].
