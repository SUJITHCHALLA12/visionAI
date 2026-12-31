# Connectors — Phase 2 scaffold (issue #4)

A connector is three parts (VISION-PLAN.md §13): a **manifest** (name,
service, exact least-privilege permissions, and the approval-gate class
of every action), an **adapter** (official API only, always), and
**tests** against mocked API responses. The registry
(`vision/connectors/base.py`) refuses undeclared actions and runs every
action through the same approval gate as tools: reads are free, writes
ask Sujith first, the kill switch blocks writes, and a headless Vision
denies writes by default. Holding a credential is never permission to
use it silently.

**Official APIs only.** Unofficial libraries that automate a personal
account are out of bounds. WhatsApp in particular is last and only via
the official WhatsApp Business Platform API on a separate number —
never a Baileys-style bridge on the personal number (VISION-PLAN.md
§9/§12). The registry rejects any connector whose manifest does not
declare `official_api=True`.

Build order (§13): Files → Shell → GitHub → Telegram → Browser →
Instagram (read) → Instagram DM (gated send) → LinkedIn (draft-only) →
WhatsApp (official, last). **GitHub lands first** because it proves the
whole shape against a real official API: manifest, gate classes, a
vault-held token, and offline mocked tests.

## GitHub connector (`vision/connectors/github.py`)

| Action | Gate | Notes |
|---|---|---|
| `get_repo` | read | Repository metadata; works unauthenticated for public repos |
| `list_issues` | read | Open issues by default; pull requests filtered out |
| `create_issue` | **outbound — approval-gated** | Requires a token |
| `create_issue_comment` | **outbound — approval-gated** | Requires a token |

### Setup

1. Create a **fine-grained personal access token** on GitHub scoped to
   *selected repositories only*, with Contents: read, Issues: read and
   write, Metadata: read. Nothing broader — a compromised connector
   must not become a compromised life.
2. Store it in the secrets vault (issue #3), not in code or `.env`:

   ```bash
   python -m vision --vault-init          # once: generate the vault key
   # set VISION_VAULT_KEY in your environment (or --vault-store-keyring)
   python -m vision --vault-set GITHUB_TOKEN
   python -m vision --vault-list          # names only, never values
   ```

   `GITHUB_TOKEN` in the environment also works and wins over the
   vault, which is handy during rotation.
3. Check the wiring offline: `python -m vision --connectors` lists the
   registered connectors and each action's gate class. `/connectors`
   does the same in the terminal REPL, and `/status` reports whether a
   token is configured (never its value).

Errors from the API surface as `ConnectorError` with the HTTP status;
the token is redacted from messages even if the API echoes it, and
connector calls are logged by connector/action name only — arguments
and credentials never enter the event log.

## Adding the next connector

1. Write the manifest first: permissions before code, every action
   declared read or write with its gate class.
2. Adapter against the official API, credentials resolved through the
   vault (`vision/secrets.py`), transport injectable for tests.
3. Tests with mocked responses: read path, gated write denied headless,
   write after approval, kill switch, error redaction.
4. Register it in `VisionCore` and document setup here.

## Files and Shell connectors (Slice 2)

- **Files** (`vision/connectors/files.py`): `read_file`/`list_dir` (read),
  `write_file` (local write), all confined to the sandbox directory —
  absolute paths and `..` escapes are refused, size capped.
- **Shell** (`vision/connectors/shell.py`): `run` is approval-gated,
  argv-list only (no shell strings, no `shell=True`), sandbox cwd,
  timeout and output caps. Headless Vision denies it by default.

## Engineering -> Tester chain

`VisionCore.engineering_tester_chain(task, test_argv)` runs Engineering,
then Tester verifies by running `test_argv` through the Shell connector.
No test command, a denied gate, or a failing run vetoes the done claim —
no evidence, no approval.
