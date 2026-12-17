# Secrets vault — design and implementation (issue #3)

Status: **implemented** (`vision/secrets.py`, tests in
`tests/test_secrets.py`). The layered decision below is what shipped:
env loading through typed `Settings`, plus an encrypted-at-rest vault
(Fernet via `cryptography`) whose key comes from the environment or the
OS keyring, with migration from env. No real secret is stored by this
document or the code.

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
2. **Implemented:** `vision/secrets.py` — `EncryptedVault` (one
   Fernet-encrypted JSON file, owner-only `0600`, atomic writes),
   `LayeredSecrets` resolution, and `migrate_from_env`. Load order is
   **explicit environment -> encrypted vault -> OS keyring**: an env
   value is a deliberate override (rotation/debugging), the vault is
   the normal home after migration, and the keyring (optional
   `keyring` package, `pip install 'vision[keyring]'`) is the last
   fallback. Connectors never touch storage directly.
3. **Vault key:** `VISION_VAULT_KEY` (a generated Fernet key) from the
   environment or the OS keyring (`--vault-init --vault-store-keyring`),
   or `VISION_VAULT_PASSPHRASE` with PBKDF2-HMAC-SHA256 key derivation
   (600k iterations, per-vault salt in the file header). The key is
   never written to the vault file or the repo, so disk theft alone
   yields ciphertext. A vault file with no key configured is ignored
   (env-only boot); a wrong key fails fast at startup.

## Rules that hold at every layer

- Secrets never enter prompts, tool arguments, or the event log;
  log redaction treats any value matching a loaded secret as toxic.
- Each connector gets its own least-privilege token; no master key.
- Outbound/destructive use of a credential stays behind the approval
  gates — holding a key is not permission to use it silently.

## Using it

```bash
python -m vision --vault-init            # generate a vault key, once
# store it as VISION_VAULT_KEY in your environment (never commit it),
# or: python -m vision --vault-init --vault-store-keyring
python -m vision --vault-migrate         # copy known env/.env secrets in
# then delete those plaintext values from .env
python -m vision --vault-list            # names only, never values
python -m vision --vault-set GITHUB_TOKEN  # hidden prompt, one secret
```

The vault file defaults to `<data_dir>/vault.json`
(`VISION_VAULT_PATH` overrides) and is gitignored. Known secret names:
`OPENAI_API_KEY`, `VISION_LOCAL_API_KEY`, `GITHUB_TOKEN`,
`TELEGRAM_BOT_TOKEN`. `Settings.from_env` supplies any of the model /
GitHub keys missing from the environment out of the vault.

## Rotation

1. Create the replacement key/token at the provider.
2. Update it in the vault (`--vault-set NAME`), the keyring, or `.env`,
   and restart Vision. Rotating the vault key itself: set the new key,
   re-migrate, and retire the old one — old vault files stay unreadable
   without it, which is the point.
3. Verify with `/status` (configured + reachable), then revoke the old
   key at the provider.
4. If a key ever reached git history or a log: revoke first, rotate
   second, clean history last — revocation is the only step that
   actually closes the hole.

## Open questions for the owner

- On the Windows PC, store the vault key in the OS keyring
  (auto-unlock on login) or keep it in the environment?
- Acceptable unlock friction for an always-on Vision (auto-unlock on
  login vs passphrase per boot)?
