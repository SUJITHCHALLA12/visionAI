# VISION workspace

The workspace has one project directory: `VISION/`. The Python brain and its Obsidian architecture vault now live together there. The design handoff files remain at the workspace root as source references.

## Where things live

- `VISION/` — the single VISION project directory.
- `VISION/obsidian/` — the canonical Obsidian vault, with architecture notes and `VISION Brain.canvas`. Open this folder as a vault in Obsidian.
- `VISION/core/`, `VISION/platforms/`, and `VISION/tests/` — shared brain, interface adapters, and offline tests.
- `AGENTS.md` — project-wide development rules.
- `MultiSocial_AI_Agent_Conversation_Handoff.md` and `prompt.md` — original design context; preserve as source references.
- `VISION_Central_Brain_Build_Prompt.md` — scoped build instructions, also copied into the Python project's `docs/` folder.

## Current implementation status

The central-brain foundation supports multiple provider adapters and has offline tests, but no live provider request has been verified. MCP and the social platform integrations are not implemented. The five later AI roles remain undefined. Read `VISION/obsidian/09 - Implementation Verification.md` for what was inspected and tested.

## Run the offline checks

From `VISION/`:

```powershell
python -m unittest discover -s tests -v
```

The tests use a fake model and do not verify API credentials or external services.
