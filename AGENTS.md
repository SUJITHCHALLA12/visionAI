\# AGENTS.md



\# VISION — Global AI Development Instructions



\## 1. Project Identity



Project Name: VISION



Full Name: Vision Intelligent Multi-Platform AI Agent



Project Description:



VISION is a modular, MCP-powered AI assistant that operates through a terminal, Instagram Direct Messages, Telegram and WhatsApp, with a configurable multi-provider LLM layer.



The system uses one central AI intelligence layer connected to multiple platform adapters and MCP tools.



All coding agents must follow this document.



\---



\## 2. Primary Development Objective



Build and maintain a reliable, secure and extensible multi-platform AI agent.



All agents must understand that VISION is one unified AI system, not four independent chatbots.



The central AI agent must be shared across all supported platforms.



Platform-specific code must remain modular and independent.



\---



\## 3. Technology Standards



Use the following technologies unless an approved architectural change is necessary:



\- Python 3.11+

\- OpenAI Python SDK and Responses API for the native OpenAI adapter

\- Anthropic Python SDK and Messages API for the Anthropic adapter

\- OpenAI-compatible Chat Completions for Groq, NVIDIA NIM, and compatible services

\- Official MCP Python SDK

\- FastMCP

\- FastAPI

\- Uvicorn

\- HTTPX

\- Pydantic

\- SQLite initially

\- PostgreSQL for production

\- python-dotenv

\- pytest



Platform integrations:



\- Instagram: Official Meta Instagram Messaging API.

\- Telegram: Official Telegram Bot API.

\- WhatsApp: Official WhatsApp Business Platform Cloud API.



Do not introduce unofficial platform automation libraries.



\---



\## 4. Global Coding Rules



Every coding agent MUST:



1\. Inspect the existing code before modifying it.

2\. Understand existing architecture before adding new modules.

3\. Reuse existing utilities and services.

4\. Avoid duplicate functionality.

5\. Write modular and reusable code.

6\. Use meaningful variable and function names.

7\. Add type hints wherever practical.

8\. Use async functions for asynchronous network operations.

9\. Implement proper exception handling.

10\. Avoid unnecessary global variables.

11\. Keep configuration separate from application logic.

12\. Never hardcode secrets.

13\. Add comments for complex logic.

14\. Maintain consistent formatting.

15\. Keep dependencies minimal.

16\. Avoid unnecessary refactoring.

17\. Do not delete working functionality without approval.

18\. Never claim tests passed unless they were actually executed.



\---



\## 5. Shared Agent Architecture



All agents must preserve this architecture:



Platform Interfaces

&#x20;   |

Platform Adapters

&#x20;   |

Message Router

&#x20;   |

Central VISION Agent

&#x20;   |

Configured LLM Provider

&#x20;   |

MCP Client

&#x20;   |

MCP Tools and Servers

&#x20;   |

External APIs and Services



The following modules are shared:



\- Agent orchestration.

\- LLM communication.

\- Tool management.

\- Conversation memory.

\- Message routing.

\- Permissions.

\- Logging.

\- Database access.



Never create duplicate AI orchestration logic inside individual platform adapters.



\---



\## 6. Agent Responsibilities



\### Central AI Agent



Responsible for:



\- Processing user messages.

\- Understanding intent.

\- Generating responses.

\- Managing tool calls.

\- Maintaining conversation context.

\- Handling errors.

\- Returning consistent responses.



\### MCP Agent / Tool Developer



Responsible for:



\- MCP server implementation.

\- Tool registration.

\- Tool discovery.

\- Tool execution.

\- Input validation.

\- Tool permissions.

\- Error reporting.



Use the official MCP Python SDK and current FastMCP conventions.



\### Instagram Integration Developer



Responsible for:



\- Meta API authentication.

\- Instagram webhook processing.

\- DM retrieval where supported.

\- Message sending.

\- API response validation.

\- Webhook security.



Use only the official Meta API.



\### Telegram Integration Developer



Responsible for:



\- Bot initialization.

\- Message handlers.

\- Command handlers.

\- Incoming message processing.

\- Outgoing responses.



Use the official Telegram Bot API.



\### WhatsApp Integration Developer



Responsible for:



\- WhatsApp Cloud API.

\- Webhook verification.

\- Incoming messages.

\- Outgoing messages.

\- Message status handling.

\- Template and messaging-window compliance.



\### Database Developer



Responsible for:



\- Database models.

\- Conversation persistence.

\- User isolation.

\- Message history.

\- Database migrations.

\- Data access layers.



\### Testing Agent



Responsible for:



\- Unit tests.

\- Integration tests.

\- API tests.

\- MCP tool tests.

\- Webhook tests.

\- Regression tests.

\- Reporting test failures accurately.



\---



\## 7. Platform Independence



Each platform must have its own adapter.



Expected platform modules:



\- platforms/instagram/

\- platforms/telegram/

\- platforms/whatsapp/

\- platforms/terminal/



Each adapter must:



1\. Receive messages.

2\. Validate incoming data.

3\. Normalize messages into the shared internal format.

4\. Pass messages to the central orchestrator.

5\. Receive the agent response.

6\. Deliver the response through the correct platform.

7\. Handle platform-specific failures.



Platform adapters must not independently implement AI reasoning.



\---



\## 8. Conversation Memory Rules



Conversation context must be isolated by platform and user.



Use a unique conversation key such as:



platform:user\_id:conversation\_id



Requirements:



\- No cross-user conversation leakage.

\- No accidental sharing of Instagram and WhatsApp histories.

\- Persistent history where configured.

\- Safe handling of deleted or expired conversations.

\- Proper database indexing.



Do not store sensitive information unnecessarily.



\---



\## 9. MCP Development Rules



All MCP tools must have:



\- Clear names.

\- Descriptions.

\- Validated input schemas.

\- Defined output structures.

\- Appropriate permissions.

\- Error handling.

\- Logging.



Never execute arbitrary shell commands or unrestricted code based on an incoming message.



Use least-privilege tool access.



Require explicit user confirmation for sensitive or irreversible actions.



MCP tools must not bypass platform API restrictions.



\---



\## 10. Security Rules



Security is mandatory.



Never:



\- Commit API keys.

\- Expose access tokens.

\- Print secrets in logs.

\- Store credentials in source code.

\- Disable authentication for production endpoints.

\- Accept unverified webhook events.

\- Send unsolicited bulk messages.

\- Bypass platform messaging policies.



Always:



\- Use environment variables.

\- Validate inputs.

\- Verify webhook signatures where supported.

\- Implement authentication and authorization.

\- Protect database access.

\- Isolate conversations.

\- Apply rate limiting.

\- Handle API failures safely.

\- Support user opt-outs.

\- Use secure HTTPS endpoints in production.



\---



\## 11. File Management Rules



Before editing:



1\. Inspect the target file.

2\. Check related imports and dependencies.

3\. Understand how the module is used.

4\. Identify potential impacts.



After editing:



1\. Check syntax.

2\. Check imports.

3\. Run relevant tests.

4\. Update documentation.

5\. Report modified files.



Never replace entire modules unnecessarily.



Never create duplicate configuration files without justification.



Never modify unrelated platform integrations without a clear reason.



\---



\## 12. Testing Requirements



Every meaningful change must be tested.



Testing standards:



\- Unit tests for individual functions.

\- Integration tests for connected modules.

\- Mock external API calls in automated tests.

\- Test invalid inputs.

\- Test missing credentials.

\- Test API errors.

\- Test duplicate webhook events.

\- Test conversation isolation.



Never use real user messaging accounts in automated tests without explicit authorization.



Report:



\- Tests executed.

\- Tests passed.

\- Tests failed.

\- Known limitations.



\---



\## 13. Documentation Requirements



Maintain:



\- README.md

\- AGENTS.md

\- .env.example

\- requirements.txt

\- API setup documentation

\- MCP tool documentation

\- Installation instructions

\- Deployment instructions



Update documentation when architecture or configuration changes.



\---



\## 14. Collaboration Rules for Multiple AI Coding Agents



When multiple coding agents work on VISION:



1\. All agents must read AGENTS.md first.

2\. All agents must follow the same architecture.

3\. All agents must respect module ownership.

4\. All agents must communicate assumptions and dependencies.

5\. Do not modify the same shared module simultaneously without coordination.

6\. Avoid duplicate implementations.

7\. Reuse shared services.

8\. Report changed files.

9\. Report unresolved dependencies.

10\. Run relevant regression tests after shared changes.



The central orchestrator and shared configuration must not be independently redesigned by different agents.



\---



\## 15. Development Workflow



Follow this workflow:



STEP 1 — Inspect



Understand existing files and project state.



STEP 2 — Plan



Identify required changes and dependencies.



STEP 3 — Implement



Write modular, maintainable code.



STEP 4 — Validate



Run syntax checks and tests.



STEP 5 — Integrate



Verify compatibility with existing modules.



STEP 6 — Document



Update README and relevant documentation.



STEP 7 — Report



Summarize completed work, changed files, test results and remaining tasks.



Do not skip steps.



\---



\## 16. Development Phase Control



Follow this development order:



PHASE 1: Terminal AI Agent.



PHASE 2: MCP Client and MCP Servers.



PHASE 3: Instagram DM Integration.



PHASE 4: Telegram Bot Integration.



PHASE 5: WhatsApp Bot Integration.



PHASE 6: Shared Memory and Database.



PHASE 7: Security and Testing.



PHASE 8: Deployment and Documentation.



Do not jump to later phases before foundational components are working.



\---



\## 17. Communication Style



All coding agents must communicate in a clear, concise and technically accurate manner.



When reporting progress:



\- Explain what was implemented.

\- Explain why it was implemented.

\- Identify files changed.

\- Identify commands executed.

\- Provide actual test results.

\- Highlight incomplete functionality.

\- Ask only for information that requires user input.



Do not overwhelm the user with unrelated technical details.



\---



\## 18. Final Rule



The project is VISION.



Every agent must treat VISION as a unified, modular, secure and extensible AI system.



Maintain architectural consistency.



Preserve existing functionality.



Never fabricate implementation results.



Follow this AGENTS.md file throughout all development activities.

