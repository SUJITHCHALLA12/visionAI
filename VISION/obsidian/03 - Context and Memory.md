# Context and Memory

Memory gives the brain continuity, while strict scoping prevents one user's information from appearing in another user's conversation.

## Required isolation

The handoff proposes a key shaped like:

```text
platform:user_id:conversation_id
```

Use platform-scoped identities. A Telegram user and an Instagram user with coincidentally similar IDs are not automatically the same person. Cross-platform identity linking would be a separate, explicit product and security decision; it is not part of the supplied plan.

## Separate three concerns

- **Conversation history:** messages needed to continue the current thread.
- **Durable memory:** selected facts retained beyond a thread, if a deliberate feature is added.
- **Operational records:** delivery IDs, deduplication keys, errors, and audit events.

Do not silently turn all chat history into permanent personal memory. Define retention, deletion, access, and sensitive-data rules before adding durable memory.

## Initial implementation direction in handoff

The handoff recommends SQLite initially and PostgreSQL later, and requires persistence/user isolation as a later phase. Its starter terminal snippet uses a previous response ID for one process-local session; that is not by itself a shared, multi-user memory system.

Related: [[00 - VISION Central Brain]], [[02 - Central Orchestrator]], [[08 - Decisions and Build Sequence]].
