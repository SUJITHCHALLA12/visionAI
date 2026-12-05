# Configure a model provider

VISION has one shared brain and a configurable LLM adapter. Select one provider at a time with `LLM_PROVIDER`; the memory, tool registry, permissions, router, and terminal interface stay shared. Provider errors are returned safely; VISION does not silently send your conversation to another provider.

## Supported providers

| `LLM_PROVIDER` | API key variable | Model variable | API style |
|---|---|---|---|
| `openai` | `OPENAI_API_KEY` | `OPENAI_MODEL` | OpenAI Responses API |
| `anthropic` | `ANTHROPIC_API_KEY` | `ANTHROPIC_MODEL` | Anthropic Messages API |
| `groq` | `GROQ_API_KEY` | `GROQ_MODEL` | OpenAI-compatible Chat Completions |
| `nvidia` | `NVIDIA_API_KEY` | `NVIDIA_MODEL` | NVIDIA NIM OpenAI-compatible Chat Completions |
| `openai_compatible` | `LLM_API_KEY` | `LLM_MODEL` | Custom OpenAI-compatible Chat Completions; requires `LLM_BASE_URL` |

Use a model available to the selected account and endpoint. For Groq and NVIDIA, the chosen model must support function/tool calling for VISION's tool loop. The generic adapter works with services that implement the OpenAI Chat Completions request/response and function-tool format; APIs with a different native format need a dedicated adapter.

Provider documentation: [OpenAI Python SDK](https://github.com/openai/openai-python), [Anthropic Python SDK](https://platform.claude.com/docs/en/api/sdks/python), [Groq OpenAI compatibility](https://console.groq.com/docs/openai), and [NVIDIA NIM API catalog](https://docs.api.nvidia.com/nim/docs/api-quickstart).

## Set credentials locally

From the `VISION/` project directory in PowerShell:

```powershell
Copy-Item .env.example .env
notepad .env
```

Choose one provider and fill only the matching key/model fields. For example, to use NVIDIA NIM:

```env
LLM_PROVIDER=nvidia
NVIDIA_API_KEY=your_nvidia_api_key
NVIDIA_MODEL=your_enabled_nim_model_id
```

For a custom compatible endpoint:

```env
LLM_PROVIDER=openai_compatible
LLM_API_KEY=your_provider_api_key
LLM_MODEL=your_enabled_model_id
LLM_BASE_URL=https://your-provider.example/v1
```

`LLM_API_KEY` and `LLM_MODEL`, when set, override the selected provider-specific key and model. `.env` is ignored by Git. Never paste a key into chat or commit it.

## Start the terminal brain

```powershell
python main.py
```

Send a short message and then enter `/exit`. Each provider may bill separately; check that provider's billing, credits, model access, and spend limits before making a live request. OpenAI API billing is separate from ChatGPT billing ([OpenAI billing guide](https://help.openai.com/en/articles/9039756-managing-billing-for-chatgpt-and-the-api-platform)).

## More providers

For another OpenAI-compatible service, use `openai_compatible` with its base URL, API key, and model ID. A provider that does not implement that API shape needs a small adapter implementing `LLMClient` in `core/llm.py`, including its message, tool-call, and tool-result format. Keep the central orchestrator provider-neutral.

Local tests use fake or mocked clients and do not make billable provider calls. Credentials for Telegram, Instagram, WhatsApp, and MCP are separate later-phase work.
