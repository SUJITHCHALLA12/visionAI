# VISION: Central Brain

One shared brain for every interface. Select OpenAI, Anthropic, Groq, NVIDIA NIM, or a custom OpenAI-compatible endpoint with `LLM_PROVIDER`.

## Run (Windows PowerShell)
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env     # then set provider, key, and model in .env
python main.py
```
Tests (no network needed): `python -m unittest discover -s tests -v` (or `pytest`).

Provider adapters are tested with mocked SDK clients. A live request still requires an account key, model access, and available usage/billing for the selected provider. See [`docs/API_SETUP.md`](docs/API_SETUP.md) for setup examples.

## Layout
`core/` brain (contracts, orchestrator, llm, memory, tool_manager, permissions, message_router, delegation, prompts) · `platforms/terminal/` adapter · `main.py` composition root · canonical Obsidian vault at `obsidian/` · `docs/` scoped build prompt.

## Not built yet
MCP client/servers, Instagram/Telegram/WhatsApp adapters, FastAPI webhooks, PostgreSQL, durable memory, the five future AIs.
