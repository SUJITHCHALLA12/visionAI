# Tools, MCP, and Permissions

MCP is the protocol boundary for discovering and invoking tools. It is not a substitute for platform APIs, credentials, account eligibility, or user authorization.

## Controlled tool path

```text
model proposes tool call -> validate schema -> check permission/policy
-> request confirmation if required -> invoke MCP tool -> inspect result
-> return result to orchestrator/model -> report outcome truthfully
```

Use least privilege. Each tool needs a clear description, validated input schema, defined output, permission rules, and safe errors. Do not expose unrestricted shell execution or arbitrary code execution to incoming messages. Require confirmation for sensitive or irreversible actions and for bulk messaging.

## Platform-specific reality

The handoff explicitly notes that MCP alone does not connect VISION to Instagram, Telegram, or WhatsApp. A tool still needs a real implementation against the official API and the required credentials and permissions. Platform adapters may also need to send replies directly through their own delivery service; keep this distinct from general-purpose tools.

## Truthful results

Distinguish a requested action, a tool invocation, and a confirmed external outcome. For messaging, only report sent when the relevant platform API confirms success.

Related: [[04 - Reasoning and Model Layer]], [[06 - Platform Adapters]], [[08 - Decisions and Build Sequence]].
