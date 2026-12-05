# Platform Adapters

Adapters connect VISION to transport-specific interfaces. They are replaceable edges around one shared brain.

## Adapter responsibilities

Each adapter receives messages, validates the platform payload, normalizes it into the shared contract, calls the router/orchestrator, and delivers the resulting response through that platform. It owns platform authentication, webhook/bot mechanics, delivery errors, and platform-specific policy details.

## Interfaces in the handoff

- Terminal: local command-line interface.
- Instagram: official Meta Instagram Messaging API, with an eligible professional account and required permissions.
- Telegram: official Telegram Bot API; polling for local development and webhooks as a deployment option.
- WhatsApp: official WhatsApp Business Platform Cloud API, including its messaging-window, template, and opt-in requirements.

These are intended interfaces, not confirmed working integrations. The handoff says none have been verified. Do not use unofficial automation or APIs.

## Boundary rule

Adapters must not implement their own model prompts, memory systems, or tool orchestration. They should pass platform identity and conversation identity safely so the shared core can keep histories isolated.

Related: [[00 - VISION Central Brain]], [[01 - Message Flow and Contracts]], [[05 - Tools, MCP, and Permissions]].
