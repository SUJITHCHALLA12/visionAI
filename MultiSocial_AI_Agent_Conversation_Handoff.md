# MultiSocial AI Agent --- Conversation Handoff

## 1. Project goal

Build **MultiSocial AI Agent**, a Python-based, MCP-powered AI assistant
with one shared AI brain and four interfaces:

1.  **Terminal** --- local command-line interface.
2.  **Instagram** --- receive and respond to Instagram Direct Messages
    using the official Meta Instagram Messaging API.
3.  **Telegram** --- interact through a Telegram bot.
4.  **WhatsApp** --- interact through the WhatsApp Business Platform
    Cloud API.

The user selected: - AI provider: **OpenAI API** - Instagram
integration: **Official Meta Instagram API** - Scope: **Terminal +
Instagram + Telegram + WhatsApp** - Guidance: **Step-by-step,
beginner-friendly**, explaining commands and files.

The project should be implemented and tested in phases. Do not claim any
integration works until credentials are configured and API/webhook tests
pass.

## 2. Architecture

Use one central agent/orchestrator rather than separate AI brains for
each platform.

``` text
Instagram webhook ─┐
Telegram bot ──────┼──> Platform adapters ──> Shared agent/orchestrator
WhatsApp webhook ──┤                              |
Terminal CLI ──────┘                              v
                                           OpenAI API
                                                  |
                                             MCP client
                                                  |
                                  MCP servers / platform tools
                                                  |
                                  APIs, memory, database, logs
```

Each platform has its own authentication and message-delivery adapter.
Conversation history should be separated by platform and user, while the
agent logic is shared.

## 3. Recommended technology stack

  Area               Technology
  ------------------ ------------------------------------------
  Language           Python
  AI                 OpenAI API, Responses API
  Tool protocol      Official MCP Python SDK
  Webhooks/backend   FastAPI + Uvicorn
  Instagram          Meta Instagram Messaging API
  Telegram           Telegram Bot API + `python-telegram-bot`
  WhatsApp           WhatsApp Business Platform Cloud API
  HTTP requests      `httpx`
  Initial database   SQLite
  Later database     PostgreSQL
  Secrets/config     `python-dotenv`
  Deployment         VPS or cloud hosting

## 4. Planned project structure

``` text
MultiSocial-AI-Agent/
│
├── venv/
├── core/
│   ├── llm.py
│   ├── memory.py
│   └── orchestrator.py
│
├── platforms/
│   ├── instagram_bot.py
│   ├── telegram_bot.py
│   └── whatsapp_bot.py
│
├── mcp_servers/
│   ├── instagram_mcp.py
│   ├── telegram_mcp.py
│   └── whatsapp_mcp.py
│
├── database/
│   └── db.py
│
├── main.py
├── agent.py
├── config.py
├── .env
├── .env.example
├── .gitignore
└── requirements.txt
```

## 5. Development roadmap

1.  **Terminal AI MVP:** create Python project, connect OpenAI API, test
    terminal conversation.
2.  **MCP integration:** implement an MCP server using the current
    official Python SDK conventions, then connect an MCP client and
    discover/call tools.
3.  **Instagram:** configure Meta developer app, professional Instagram
    account, permissions, access token, webhook subscriptions, read and
    reply to eligible DM conversations.
4.  **Telegram:** create bot through `@BotFather`, configure token,
    connect incoming messages to shared agent, send replies.
5.  **WhatsApp:** configure Meta app and WhatsApp Business Cloud API,
    webhook verification and message sending.
6.  **Shared memory and production readiness:** isolate conversations by
    platform/user, add persistence, logging, retries, deduplication,
    permissions, opt-out handling and deployment.

## 6. Windows setup instructions already shared

Open PowerShell or the VS Code terminal.

Check versions:

``` powershell
python --version
node --version
```

Create and enter the project directory:

``` powershell
mkdir MultiSocial-AI-Agent
cd MultiSocial-AI-Agent
```

Create and activate a virtual environment:

``` powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, run this for the current process and
activate again:

``` powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
```

Create directories:

``` powershell
mkdir core
mkdir platforms
mkdir mcp_servers
mkdir database
```

Create initial files:

``` powershell
New-Item main.py
New-Item agent.py
New-Item config.py
New-Item .env
New-Item .env.example
New-Item .gitignore
New-Item requirements.txt
```

Initial `requirements.txt`:

``` text
openai
python-dotenv
mcp[cli]
fastapi
uvicorn
httpx
python-telegram-bot
```

Install dependencies:

``` powershell
pip install -r requirements.txt
```

## 7. OpenAI configuration

Create an API key in the OpenAI developer platform. API usage/billing is
separate from a ChatGPT subscription.

The `.env` file should contain the real key locally:

``` env
OPENAI_API_KEY=your_actual_api_key
OPENAI_MODEL=YOUR_AVAILABLE_API_MODEL

TELEGRAM_BOT_TOKEN=
INSTAGRAM_ACCESS_TOKEN=
WHATSAPP_ACCESS_TOKEN=
```

An earlier example used `gpt-5.5` as a placeholder. **Verify the exact
model identifier available to the user's API account** and replace
`YOUR_AVAILABLE_API_MODEL` accordingly. A ChatGPT product model label is
not necessarily a valid API model ID.

`.env.example` should contain placeholders only, never real secrets.

`.gitignore`:

``` text
venv/
.env
__pycache__/
*.pyc
```

## 8. Initial terminal agent code shared

The first MVP uses OpenAI's Responses API and simple chained response
context for one terminal session.

`agent.py`:

``` python
import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("OPENAI_API_KEY")
model = os.getenv("OPENAI_MODEL")

if not api_key:
    raise ValueError("OPENAI_API_KEY is missing in .env")

if not model:
    raise ValueError("OPENAI_MODEL is missing in .env")

client = OpenAI(api_key=api_key)


class MultiSocialAgent:

    def __init__(self):
        self.previous_response_id = None

    def chat(self, message):

        try:
            request = {
                "model": model,
                "instructions": """
                You are MultiSocial AI, an intelligent
                multi-platform messaging assistant.

                Your responsibilities:
                1. Answer questions clearly.
                2. Help users with their requests.
                3. Be friendly and professional.
                4. Never claim to send a message
                   unless it was actually sent.
                """,
                "input": message
            }

            if self.previous_response_id:
                request["previous_response_id"] = (
                    self.previous_response_id
                )

            response = client.responses.create(**request)

            self.previous_response_id = response.id

            return response.output_text

        except Exception as error:
            return f"Agent error: {error}"
```

`main.py`:

``` python
from agent import MultiSocialAgent

agent = MultiSocialAgent()

print("=" * 45)
print("       MULTISOCIAL AI AGENT")
print("=" * 45)

print("AI Agent is running!")
print("Type 'exit' to stop.\\n")

while True:

    user_message = input("You: ").strip()

    if user_message.lower() == "exit":
        print("Agent stopped.")
        break

    if not user_message:
        continue

    response = agent.chat(user_message)

    print("\\nMultiSocial AI:", response)
    print()
```

Run:

``` powershell
python main.py
```

Expected behavior: terminal asks for a message, sends it to OpenAI,
prints the response, and exits when the user types `exit`.

This MVP has **not yet been confirmed as run successfully**. It is not
yet connected to MCP, Instagram, Telegram or WhatsApp.

## 9. Important corrections and implementation caveats

-   An earlier illustrative Instagram MCP snippet used `MCPServer`. The
    correct current direction is to use the official MCP Python SDK's
    `FastMCP` server conventions. Confirm the installed SDK version and
    its API before writing the server.
-   MCP is a protocol for exposing tools/resources/prompts; it does not
    itself grant access to Instagram, Telegram or WhatsApp. Each
    integration still needs its platform API, credentials, permissions
    and implementation.
-   Instagram messaging requires an eligible Instagram professional
    account, Meta app configuration, appropriate permissions/access,
    tokens and webhook setup. Messaging is subject to Meta's rules and
    conversation/user-initiated messaging constraints; it is not an
    unrestricted way to DM arbitrary accounts.
-   Telegram bot setup: create a bot with `@BotFather`, securely store
    the token, then use polling for local development or webhooks for
    deployment.
-   WhatsApp integration should use the official WhatsApp Business
    Platform Cloud API, with a Meta app, business setup, phone number
    ID, access token and webhook verification. Follow WhatsApp's
    customer-service window, template and opt-in rules.
-   Verify webhook signatures, authenticate endpoints, deduplicate
    webhook events, rate-limit requests, protect tokens, isolate users'
    conversation histories, log safely, and provide opt-out handling.
-   Never store access tokens in source code or commit `.env`.
-   Add human approval for sensitive actions or bulk messaging.
-   Never report a message as sent unless the platform API confirms
    success.

## 10. Current checkpoint

**Status: Setup instructions and starter code have been provided, but
the user has not yet confirmed execution.**

The next step is to ask whether the user has: - Created the project and
virtual environment. - Installed requirements successfully. - Added a
valid OpenAI API key and a valid API model identifier. - Run
`python main.py` successfully.

If there is an error, ask for the complete terminal error and
troubleshoot one step at a time.

If the terminal MVP works, proceed to Phase 2: implement a small custom
MCP server with `FastMCP`, create an MCP client that lists and calls
tools, and connect that tool-calling flow to the central agent. Then
integrate platform APIs one at a time.

## 11. User guidance preferences

-   Explain in beginner-friendly language.
-   Give commands one step at a time for Windows PowerShell.
-   Explain what each file and code section does.
-   Test each phase before proceeding.
-   Do not overwhelm the user with all platform setup requirements at
    once.
-   The project is intended to become a portfolio project demonstrating
    Python, Generative AI, MCP, APIs, webhooks, backend integration and
    multi-platform automation.
