# Central Orchestrator

The orchestrator is the brain's coordinator. It receives a normalized request and returns a normalized response. Every interface reaches this same service; adapters must not contain independent reasoning loops.

## Responsibilities

- Establish request and conversation scope.
- Load only the matching conversation context.
- Call the configured reasoning/model layer.
- Handle a model-requested tool flow through policy and MCP services.
- Feed tool results back into reasoning when needed.
- Apply timeouts, bounded retries, and error handling at service boundaries.
- Return a response with truthful action status.
- Emit useful operational logs without exposing secrets or unnecessary message content.

## Keep responsibilities separate

The orchestrator coordinates; it should not embed Telegram parsing, Meta webhook verification, SQL statements, or every tool implementation. Delegate those to adapters, repositories, and tool services respectively.

## Future AI extension seam

The handoff mentions one central agent. The user's later vision includes five additional AIs, but their roles are not specified in the supplied files. Keep a future delegation interface here, but do not create five competing orchestrators or assign invented specialties. See [[07 - Future AI Components]].

Related: [[01 - Message Flow and Contracts]], [[03 - Context and Memory]], [[04 - Reasoning and Model Layer]], [[05 - Tools, MCP, and Permissions]].
