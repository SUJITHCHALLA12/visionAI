# Reasoning and Model Layer

This layer turns the current request plus approved context into either a user-facing answer or a structured request for a tool. It provides one internal interface and translates provider-specific requests and responses. The model is one component of the brain, not the whole architecture.

## Responsibilities

- Support OpenAI Responses, Anthropic Messages, and OpenAI-compatible Chat Completions providers.
- Select provider, model, API key, and compatible endpoint from environment/configuration, not hardcoded source.
- Pass only context needed for the current isolated conversation.
- Support tool requests as proposals to be checked by [[05 - Tools, MCP, and Permissions]].
- Return errors safely and avoid claiming actions that did not happen.

## Important boundary

The model can propose an action; deterministic application code enforces permissions and validates arguments. A natural-language instruction is not authorization to run arbitrary shell code or perform an irreversible action.

## Provider support and boundaries

- `openai`: native OpenAI Responses adapter.
- `anthropic`: native Anthropic Messages adapter.
- `groq` and `nvidia`: OpenAI-compatible Chat Completions adapters with provider defaults.
- `openai_compatible`: custom compatible endpoint configured with `LLM_BASE_URL`.

Compatible does not mean every API is identical. Providers differ in model IDs, tool support, request limits, and billing. A native API with a different wire format needs a dedicated adapter. VISION never silently changes provider after an error.

## Config and claims

Verify that the selected provider project can use the configured model ID and that the model supports tool calling. Treat model availability and API behavior as deployment configuration to verify, not assumptions encoded in the graph. Never claim a live integration works until it has actually been configured and exercised.

Related: [[02 - Central Orchestrator]], [[05 - Tools, MCP, and Permissions]].
