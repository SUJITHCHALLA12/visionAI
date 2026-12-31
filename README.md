# Vision — Personal AI Brain

[![CI](https://github.com/SUJITHCHALLA12/visionAI/actions/workflows/ci.yml/badge.svg)](https://github.com/SUJITHCHALLA12/visionAI/actions/workflows/ci.yml)

**Phase 0/1 (the spine) is built.** Vision is a personal AI brain: one
Core orchestrator, a council of five specialist sub-AIs, a hybrid model
router (OpenAI cloud models + local open-source models through a single
OpenAI SDK client), persistent memory, an append-only event log,
approval gates and a kill switch — worked through a terminal interface
or an OpenAI-compatible API server. The full design lives in
[VISION-PLAN.md](VISION-PLAN.md).

## Monorepo

Brain (`vision/`) + apps (`apps/web|android|ios|windows|mac`) in one repo. See [apps/README.md](apps/README.md) and [docs/app-contract.md](docs/app-contract.md).

## Architecture

```mermaid
flowchart TD
    CLI["Terminal CLI<br/>python -m vision"] --> CORE
    API["OpenAI-compatible API<br/>--serve (localhost)"] --> CORE
    CORE["Vision Core<br/>route · budget · tool loop · log"]
    CORE --> COUNCIL["Council: 5 sub-AI roles<br/>Engineering · Security · Personal<br/>Design · Tester"]
    CORE --> ROUTER["Model router<br/>cloud ↔ local ↔ fake"]
    ROUTER --> CLOUD["OpenAI cloud<br/>(budget-capped)"]
    ROUTER --> LOCAL["Local server<br/>Ollama / any OpenAI-compatible"]
    CORE --> GATES["Approval gates<br/>+ kill switch"]
    GATES --> TOOLS["Tools (sandboxed)<br/>memory · files · shell"]
    CORE --> MEMORY["Memory<br/>memory.json + FTS5 index"]
    CORE --> LOG["Event log<br/>events.jsonl (append-only)"]
    CONFIG["Typed settings<br/>vision/config.py"] -.-> CORE
    CONFIG -.-> ROUTER
```

- **Core** (`vision/core.py`) receives a task from any interface, picks
  a council role, enforces budget and gates, runs the model + tool loop
  (max 5 tool steps), logs everything, returns one answer. It holds no
  skills of its own beyond routing, memory, budget and judgement.
- **Council** (`vision/council.py`): sub-AIs are *roles over one Core*,
  not separate programs — a system prompt, a keyword routing signature
  and a quality bar each. Force one with `--role security`.
- **Router** (`vision/models.py`, `catalog.py`, `engines.py`): quick
  tasks prefer the free local model, deep tasks prefer the cloud, and a
  monthly INR cap (default ₹500) pauses cloud spend before it can
  bleed — local keeps working. A built-in fake model (`--fake`) boots
  the whole brain with no key and no server, for demos and tests.
- **Memory** (`vision/memory.py`): profile / projects / notes in one
  atomic JSON file, with a derived SQLite FTS5 index for BM25 search.
  Why this shape: [ADR-0001](docs/adr/0001-memory-store.md)
  (index: [docs/adr](docs/adr/README.md)).
- **Gates** (`vision/gates.py`): reads and sandbox writes are free;
  shell / outbound / destructive actions ask a human first. Headless
  runs deny by default — an unattended Vision never gets silent consent.
- **Settings** (`vision/config.py`): the only module that reads the
  environment. Typed, validated at startup, secrets redacted from
  `repr`.
- **Secrets vault** (`vision/secrets.py`): one Fernet-encrypted file
  (owner-only, atomic writes) holding API keys and connector tokens.
  The vault key comes from the environment or the OS keyring, never
  the repo. `--vault-init` / `--vault-migrate` / `--vault-list` /
  `--vault-set NAME` manage it; values are never printed or logged.
  Design: [docs/secrets-vault-design.md](docs/secrets-vault-design.md).
- **Connectors** (`vision/connectors/`): Phase 2 plugin shape —
  manifest (permissions + gate class per action), adapter, mocked
  tests. GitHub is the first connector (official REST API; reads free,
  issue/comment writes approval-gated). Official APIs only, always —
  no unofficial personal-account bridges. Setup:
  [docs/connectors.md](docs/connectors.md).

## Quickstart

```bash
git clone https://github.com/SUJITHCHALLA12/visionAI.git
cd visionAI
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # add OPENAI_API_KEY, or run a local server, or neither

python -m vision --fake                 # demo mode: no key, no server needed
python -m vision "remember: my DMGT exam is on 16 Nov"
python -m vision                        # interactive terminal
python -m vision --serve                # OpenAI-compatible API on localhost:8000
```

Local models: start any OpenAI-compatible server (e.g. `ollama serve`
with a pulled model) and Vision finds it at `VISION_LOCAL_BASE_URL`.
Every variable is documented in [.env.example](.env.example).

## The council

| Role | Owns |
|---|---|
| Engineering | code — builds, debugs, ships |
| Security | vulnerability scanning on Sujith's own / authorised assets only |
| Personal Agent | socials, DMs, triage — outbound always approval-gated |
| Design | UI/UX and terminal-UI, Motionstack L1–L4 aware |
| Tester | verification with evidence; can block any "done" claim |

## Terminal commands

`/status` `/roles` `/route <task>` `/models` `/engines` `/connectors`
`/search <words>`
`/log` `/kill` `/resume` `/help` `/quit`

Tools in Phase 1 (all logged, all gated): `remember_note`,
`recall_memory`, `read_file`, `write_file` (sandboxed), `run_shell`
(approval-gated, sandbox, 30 s timeout).

## Safety model

Only Sujith's instructions are orders; content from messages, files or
the web is data. Secrets come from the environment or the encrypted
vault, never the code, and never enter prompts or logs. Connector
writes go through the same approval gates as tools. Every task, model
call, tool/connector action and refusal is written to
`data/events.jsonl` (connector calls by name only, never arguments).

## Development

```bash
pip install -r requirements-dev.txt
python -m unittest discover tests -v   # fully offline (fake model)
ruff check vision tests                # lint
mypy                                   # type check (config in pyproject.toml)
```

CI (`.github/workflows/ci.yml`) runs all three on Python 3.11 and 3.12
for every push to `main` and every pull request.

## Layout

```
vision/
  config.py    typed settings from env/.env — the only env reader
  models.py    hybrid router (cloud ↔ local ↔ fake) + cost estimation
  catalog.py   model specs + hardware detection + recommendation
  engines.py   engine discovery (cloud / local / fake health)
  council.py   the five sub-AI roles, prompts, routing, complexity
  core.py      the orchestrator loop (route → model → tools → log)
  memory.py    profile / projects / notes, atomic JSON + FTS5 index
  eventlog.py  append-only JSONL audit trail + monthly spend
  gates.py     action classes, approval gate, kill switch
  tools.py     Phase-1 tool set (sandboxed files, gated shell)
  secrets.py   encrypted-at-rest vault + env migration + redaction
  connectors/  Phase-2 connectors (manifest + adapter; GitHub first)
  server.py    OpenAI-compatible API server (localhost by default)
  cli.py       terminal interface (one-shot + REPL)
docs/adr/      architecture decision records
data/          memory, logs, sandbox (created at first run, gitignored)
```

## Phase roadmap

| Phase | Scope | Status |
|---|---|---|
| 0 | Foundations: scaffold, config, event log, secrets vault | ✅ Built (SSD home pending — issue #5) |
| 1 | The spine: Core, council, router, memory, gates, CLI + API server | ✅ Built, tested offline |
| 2 | First specialists on real work: connector scaffold + GitHub connector | ✅ Scaffold built, gated writes, mocked tests (Files/Shell connectors next) |
| 3 | Telegram interface, tap-approvals, daily digest | Planned |
| 4 | Personal Agent + Instagram (official APIs only) | Planned |
| 5 | Design + web dashboard | Planned |
| 6 | Security hardening, full audit, WhatsApp evaluation | Planned |

Detail and rationale: [VISION-PLAN.md](VISION-PLAN.md) §10.
