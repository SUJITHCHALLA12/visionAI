\# MASTER PROJECT PROMPT — VISION AI



\## Project Identity



Project Name: VISION  

Full Name: Vision Intelligent Multi-Platform AI Agent  

Project Type: MCP-Powered Autonomous Multi-Platform AI Assistant  

Primary Language: Python  

AI Providers: OpenAI, Anthropic, Groq, NVIDIA NIM, and configurable OpenAI-compatible APIs  

Communication Platforms: Instagram, Telegram, WhatsApp and Terminal.



\## 1. Project Objective



Build VISION, an intelligent, modular, MCP-powered AI agent that can operate through a terminal interface and communicate through multiple messaging platforms.



VISION must have one central AI brain and multiple independent platform integrations.



The same AI intelligence must power:

\- Terminal AI assistant.

\- Instagram DM assistant.

\- Telegram bot.

\- WhatsApp bot.



A message received from any platform must be routed to the same central agent architecture.



Do not create completely separate AI brains for each platform.



\## 2. Core Requirements



\### A. Central AI Agent



Build one central AI agent with a provider-neutral LLM interface. Support OpenAI, Anthropic, Groq, NVIDIA NIM, and configurable OpenAI-compatible endpoints.



Responsibilities:

\- Understand natural-language messages.

\- Generate intelligent responses.

\- Maintain conversation context.

\- Decide when tools are required.

\- Discover and invoke MCP tools.

\- Handle errors gracefully.

\- Maintain separate conversation histories for different users and platforms.

\- Support extensible agent capabilities.



Use each provider's native API and implement provider-neutral tool calling: OpenAI Responses API, Anthropic Messages API, and Chat Completions for OpenAI-compatible providers. The selected provider and model must be configurable; do not silently switch providers on errors.



Keep the AI model configurable through environment variables.



Never hardcode model names, API keys or secrets.



\### B. MCP Architecture



Use the official Model Context Protocol Python SDK.



Implement:

\- MCP client manager.

\- MCP server manager.

\- Tool discovery.

\- Tool invocation.

\- Tool result processing.

\- Connection lifecycle management.

\- Error handling.

\- Tool permission management.



Create modular MCP servers for:

1\. Instagram.

2\. Telegram.

3\. WhatsApp.

4\. Additional tools in the future.



Use FastMCP for Python MCP server implementations where appropriate.



MCP must be a real functional integration, not a collection of mock functions.



\### C. Instagram Integration



Use the official Meta Instagram Messaging API.



Requirements:

\- Connect an eligible Instagram Professional account.

\- Implement Meta authentication and token management.

\- Receive incoming DMs using webhooks.

\- Retrieve supported conversation and message information.

\- Generate responses using the central VISION AI agent.

\- Send replies using the official API.

\- Handle webhook verification.

\- Verify webhook signatures where supported.

\- Handle duplicate events and API failures.

\- Respect Meta permissions, messaging windows and platform policies.



Do not use unofficial Instagram scraping libraries, browser automation or private APIs.



\### D. Telegram Integration



Use the official Telegram Bot API.



Requirements:

\- Create and configure the Telegram bot.

\- Receive incoming messages.

\- Send messages through the official Bot API.

\- Connect incoming messages to the central AI agent.

\- Maintain independent conversation history.

\- Support commands such as /start and /help.

\- Implement error handling and user access controls.



Use polling for local development and support webhooks for deployment.



\### E. WhatsApp Integration



Use the official WhatsApp Business Platform Cloud API.



Requirements:

\- Configure Meta application and WhatsApp Business Platform.

\- Receive messages using webhooks.

\- Verify webhook requests.

\- Process incoming messages.

\- Send AI-generated replies.

\- Handle message IDs and delivery status.

\- Respect opt-in requirements, customer-service windows and approved message templates.



Never use unofficial WhatsApp automation libraries.



\### F. Terminal Interface



Build an interactive terminal interface.



Requirements:

\- Attractive CLI interface.

\- Continuous conversation.

\- Clear AI responses.

\- Exit command.

\- Help command.

\- Conversation history.

\- Error messages.

\- Ability to test MCP tools.



Use a clean terminal presentation without making the interface unnecessarily complicated.



\## 3. Shared AI Architecture



Implement this architecture:



Platform Interfaces

&#x20;   |

&#x20;   |-- Terminal

&#x20;   |-- Instagram

&#x20;   |-- Telegram

&#x20;   |-- WhatsApp

&#x20;   |

Platform Adapters

&#x20;   |

Central Message Router

&#x20;   |

VISION AI Orchestrator

&#x20;   |

Configured LLM Provider

&#x20;   |

MCP Client Manager

&#x20;   |

MCP Servers and Tools

&#x20;   |

Platform APIs / Database / External Services



All interfaces must reuse the same agent logic.



Each conversation must have a unique identifier based on platform and user identity.



\## 4. Recommended Technology Stack



Backend:

\- Python 3.11+

\- FastAPI

\- Uvicorn

\- Pydantic



AI:

\- OpenAI Python SDK with Responses API
\- Anthropic Python SDK with Messages API
\- OpenAI-compatible Chat Completions adapter for Groq, NVIDIA NIM, and custom endpoints



MCP:

\- Official MCP Python SDK

\- FastMCP



Integrations:

\- Meta Instagram Messaging API

\- Telegram Bot API

\- WhatsApp Business Cloud API

\- HTTPX



Database:

\- SQLite for initial development

\- PostgreSQL for production



Configuration:

\- python-dotenv

\- Environment variables



Testing:

\- pytest

\- HTTPX test client



Logging:

\- Python logging module



\## 5. Project Structure



Create a clean, modular project structure:



VISION/

|

|-- main.py

|-- config.py

|-- requirements.txt

|-- .env

|-- .env.example

|-- .gitignore

|-- AGENTS.md

|-- README.md

|

|-- core/

|   |-- agent.py

|   |-- orchestrator.py

|   |-- message\_router.py

|   |-- llm.py

|   |-- memory.py

|   |-- tool\_manager.py

|   |-- permissions.py

|

|-- mcp/

|   |-- client\_manager.py

|   |-- server\_manager.py

|   |-- servers/

|       |-- instagram\_server.py

|       |-- telegram\_server.py

|       |-- whatsapp\_server.py

|

|-- platforms/

|   |-- terminal/

|   |   |-- cli.py

|   |

|   |-- instagram/

|   |   |-- client.py

|   |   |-- webhook.py

|   |   |-- service.py

|   |

|   |-- telegram/

|   |   |-- bot.py

|   |   |-- handlers.py

|   |

|   |-- whatsapp/

|       |-- client.py

|       |-- webhook.py

|       |-- service.py

|

|-- database/

|   |-- connection.py

|   |-- models.py

|   |-- repositories.py

|

|-- utils/

|   |-- logger.py

|   |-- security.py

|   |-- validators.py

|

|-- tests/

|   |-- test\_agent.py

|   |-- test\_mcp.py

|   |-- test\_router.py

|   |-- test\_platforms.py

|

|-- docs/



You may adjust the structure when technically justified, but maintain modularity and document important changes.



\## 6. Development Methodology



Build VISION incrementally.



PHASE 1:

\- Project initialization.

\- Virtual environment.

\- Dependencies.

\- Environment configuration.

\- Configurable LLM provider connection (one selected provider at a time).

\- Working terminal AI.



PHASE 2:

\- MCP server implementation.

\- MCP client implementation.

\- Tool discovery.

\- Tool invocation.

\- Connect MCP tools to the central agent.



PHASE 3:

\- Instagram developer setup.

\- Official API integration.

\- Webhook implementation.

\- DM processing and replies.



PHASE 4:

\- Telegram bot.

\- Message handling.

\- Central agent connection.



PHASE 5:

\- WhatsApp Cloud API.

\- Webhooks.

\- Message handling.

\- Central agent connection.



PHASE 6:

\- Shared conversation memory.

\- Database integration.

\- User isolation.

\- Permissions and security.



PHASE 7:

\- Testing.

\- Logging.

\- Deployment.

\- Documentation.

\- Final demonstration.



\## 7. Important Development Instructions



Follow these rules throughout development:



1\. Inspect the existing project before creating or modifying files.

2\. Do not overwrite existing working code without understanding it.

3\. Never generate the entire project as disconnected code snippets.

4\. Implement working modules with proper imports and integration.

5\. Test each module before moving to the next phase.

6\. Explain commands and code changes.

7\. Maintain a working README.

8\. Update AGENTS.md when shared development rules change.

9\. Never expose API keys or tokens.

10\. Never commit .env.

11\. Do not use unofficial platform APIs.

12\. Do not claim a feature works when it is only a placeholder.

13\. Clearly identify incomplete integrations.

14\. Use proper exception handling.

15\. Keep platform integrations independent.

16\. Avoid unnecessary dependencies.

17\. Follow current official SDK documentation instead of outdated examples.

18\. Never fabricate credentials, permissions or API responses.



\## 8. Security Requirements



\- Secure secret management.

\- Webhook signature validation.

\- Input validation.

\- API rate limiting.

\- User authentication and authorization.

\- Conversation isolation.

\- Duplicate webhook protection.

\- Audit logging.

\- Safe error handling.

\- User opt-out support.

\- Human confirmation for sensitive or bulk actions.



\## 9. Expected Deliverables



At the end of development, VISION should have:



\- Functional terminal AI assistant.

\- Functional MCP client.

\- Working custom MCP servers.

\- Official Instagram DM integration.

\- Functional Telegram bot.

\- Functional WhatsApp bot.

\- Shared central AI agent.

\- Persistent conversation memory.

\- Database integration.

\- Tests.

\- README documentation.

\- Installation instructions.

\- Environment configuration template.

\- Deployment guide.



\## 10. How You Must Work



Act as a senior Python AI engineer and software architect.



Work step by step.



For every phase:

1\. Explain the objective.

2\. Inspect relevant files.

3\. Implement the code.

4\. Explain important changes.

5\. Run tests.

6\. Fix errors.

7\. Update documentation.

8\. Confirm completion before starting the next phase.



Do not rush through all phases.



Do not ask me to manually write code that you can implement in the project.



Ask me only when an external credential, account permission, platform configuration or important product decision is required.



\## Final Instruction



Start by inspecting the existing project directory and its files.



Read AGENTS.md before making changes.



Identify what is already implemented, what is missing and whether the environment is ready.



Then implement PHASE 1 only.



Do not jump to Instagram, Telegram or WhatsApp before the terminal AI and foundational architecture are tested.



The project name is VISION. Use this name consistently throughout code, terminal output, documentation and project branding.

