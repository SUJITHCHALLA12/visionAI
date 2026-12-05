# Decisions and Build Sequence

## Grounded decisions

| Topic | What the supplied handoff says | Status |
|---|---|---|
| Product identity | VISION, one shared assistant across terminal, Instagram, Telegram, and WhatsApp | Stated goal |
| Language and AI | Python 3.11+; OpenAI, Anthropic, Groq, NVIDIA NIM, and compatible-provider adapters | Implemented provider interface; live accounts not verified |
| OpenAI adapter | Official OpenAI Python SDK and Responses API | Implemented; live request not verified |
| Anthropic adapter | Official Anthropic Python SDK and Messages API | Implemented; live request not verified |
| Groq/NVIDIA/custom adapter | OpenAI-compatible Chat Completions | Implemented; model/tool support varies by endpoint |
| Tools | Official MCP Python SDK; FastMCP where appropriate | Planned, not implemented |
| Web backend | FastAPI and Uvicorn | Recommended stack |
| Storage | SQLite first, PostgreSQL later | Recommended sequence |
| Conversation isolation | Platform + user + conversation scope | Requirement |
| Terminal MVP | Starter code was shared | Not confirmed as run |
| MCP/platforms | Must be implemented and configured | Not connected/verified |
| Five future AIs | Mentioned by user in this request; roles absent from handoff | Open design |

## Suggested build sequence

1. Agree on the internal request/response contract and central orchestrator boundary.
2. Implement and verify a minimal terminal path through that shared core.
3. Add context persistence and prove conversation isolation.
4. Add MCP discovery and controlled tool invocation, with permissions and clear results.
5. Add interfaces one at a time using official APIs and their actual setup requirements.
6. Define the five future AI roles and contracts before adding delegation.
7. Add deployment hardening, observability, retention controls, and broader integration checks.

This sequence preserves the handoff's phase-first intent while making the shared brain's boundaries explicit. It does not assert that any phase is complete.

## Questions to settle when implementation begins

- What should the assistant's durable memory retain, and for how long?
- Which actions require explicit confirmation?
- How will platform identities be scoped and access controlled?
- What are the five future AI components' specific jobs?
- Which interface is the first real deployment target after terminal validation?

Related: [[00 - VISION Central Brain]], [[03 - Context and Memory]], [[05 - Tools, MCP, and Permissions]], [[07 - Future AI Components]].
