# Secrets vault — design (issue #3, design only)

Status: **design**. Nothing here is implemented yet beyond the current
env-only loading; no real secret is stored by this document or the code.

## What Vision holds

- Model API keys today (OpenAI-compatible cloud key; local server key).
- Connector credentials later (GitHub, Telegram, social APIs) — each a
  least-privilege token, scoped to exactly what that connector needs.

## Threat model

Vision is an always-on personal agent holding credentials, reading
untrusted content (messages, web pages). The realistic threats, in
order: (1) a key committed to the public repo; (2) a key leaking into
logs, prompts, or tool output shown to a model; (3) prompt injection
talking the agent into revealing or using a key outside its gate;
(4) another local process/user reading the key file; (5) disk theft.
Out of scope: a fully compromised owner account — no vault survives
that, and pretending otherwise would be dishonest.

## Options considered

| Option | Verdict |
|---|---|
| Env vars / `.env` file (today) | Simple, standard, works headless. Plaintext at rest; safety depends on `.gitignore` + file permissions. |
| OS keyring (Windows Credential Manager / Secret Service / Keychain) | Best at-rest protection on a personal machine, no passphrase to manage. Awkward headless/SSH; per-OS code paths. |
| Encrypted local store (age/Fernet, passphrase-derived key) | Portable, one file, auditable. Passphrase entry fights always-on/headless use; a stored passphrase defeats it. |
| Cloud secret manager | Wrong shape for a local-first personal brain; adds an account, a bill, and a network dependency. |

## Decision (proposed)

Layered, in this order:

1. **Now (done):** env-only loading through the typed `Settings` module
   (`vision/config.py` — the only `os.environ` reader), `.env`
   gitignored, `.env.example` placeholders only, key fields redacted
   from `repr`, and keys never written to the event log (only
   `cloud_configured: true/false`).
2. **Next:** load order `OS keyring -> environment -> .env`, behind a
   small `vision/secrets.py` interface (`get_secret(name) -> str | None`)
   so connectors never touch storage directly. Keyring via the
   `keyring` package as an optional dependency; env remains the
   headless fallback.
3. **Later, if the SSD home lands:** encrypted store for connector
   tokens with the passphrase in the OS keyring, so disk theft alone
   yields nothing.

## Rules that hold at every layer

- Secrets never enter prompts, tool arguments, or the event log;
  log redaction treats any value matching a loaded secret as toxic.
- Each connector gets its own least-privilege token; no master key.
- Outbound/destructive use of a credential stays behind the approval
  gates — holding a key is not permission to use it silently.

## Rotation

1. Create the replacement key/token at the provider.
2. Update it in the keyring (or `.env`), restart Vision.
3. Verify with `/status` (configured + reachable), then revoke the old
   key at the provider.
4. If a key ever reached git history or a log: revoke first, rotate
   second, clean history last — revocation is the only step that
   actually closes the hole.

## Open questions for the owner

- Keyring-first on the Windows PC, or stay env-only until Phase 2
  connectors make the token count justify it?
- Acceptable unlock friction for an always-on Vision (auto-unlock on
  login vs passphrase per boot)?
