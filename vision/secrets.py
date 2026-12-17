"""Secrets vault — encrypted-at-rest store for Vision's credentials (issue #3).

Design: ``docs/secrets-vault-design.md``. The rules that hold here:

- Secrets live in one encrypted file (Fernet: AES-128-CBC + HMAC-SHA256,
  via the ``cryptography`` package), never in the repo, prompts, or logs.
- The vault key comes from the environment (``VISION_VAULT_KEY``, a Fernet
  key, or ``VISION_VAULT_PASSPHRASE``, from which the key is derived with
  PBKDF2-HMAC-SHA256) or from the OS keyring when the optional ``keyring``
  package is installed. The key itself is never written to the vault file.
- Resolution order for a secret: explicit environment value first (an
  override for rotation/debugging), then the encrypted vault, then the OS
  keyring. Migration copies known env secrets into the vault so the
  plaintext copies can then be deleted from ``.env``.

This module never reads ``os.environ`` itself — callers pass a mapping in,
keeping ``vision/config.py`` the only environment reader.
"""
from __future__ import annotations

import base64
import importlib
import json
import os
import re
import tempfile
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

try:  # cryptography is a runtime dependency; degrade with a clear error.
    from cryptography.fernet import Fernet, InvalidToken
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
except ImportError:  # pragma: no cover - exercised only without the dep
    Fernet = None  # type: ignore[assignment,misc]
    InvalidToken = Exception  # type: ignore[assignment,misc]
    hashes = None  # type: ignore[assignment]
    PBKDF2HMAC = None  # type: ignore[assignment,misc]

VAULT_VERSION = 1
_PBKDF2_ITERATIONS = 600_000
_NAME_RE = re.compile(r"^[A-Z][A-Z0-9_]*$")

#: Secret names Vision knows about today; migration copies these from env.
KNOWN_SECRET_NAMES: tuple[str, ...] = (
    "OPENAI_API_KEY",
    "VISION_LOCAL_API_KEY",
    "GITHUB_TOKEN",
    "TELEGRAM_BOT_TOKEN",
)

KEYRING_SERVICE = "vision"
KEYRING_VAULT_KEY_USERNAME = "vault-key"

KeyringGet = Callable[[str, str], "str | None"]


class VaultError(RuntimeError):
    """Raised when the vault cannot be opened, read, or written."""


def _require_cryptography() -> None:
    if Fernet is None:
        raise VaultError(
            "The secrets vault needs the 'cryptography' package: "
            "pip install cryptography (it is in requirements.txt)."
        )


def generate_vault_key() -> str:
    """Return a fresh Fernet key to store in env or the OS keyring."""
    _require_cryptography()
    return Fernet.generate_key().decode("ascii")


def _validate_name(name: str) -> str:
    if not _NAME_RE.match(name):
        raise VaultError(
            f"Invalid secret name {name!r}: use env-style names "
            "(uppercase letters, digits, underscores)."
        )
    return name


class EncryptedVault:
    """One encrypted JSON file holding ``{name: value}`` secrets.

    Open with exactly one of ``key`` (a Fernet key from
    :func:`generate_vault_key`) or ``passphrase`` (key derived via
    PBKDF2-HMAC-SHA256; the random salt lives in the file header).
    The file is created on first write with owner-only permissions.
    """

    def __init__(
        self,
        path: Path,
        *,
        key: str | bytes | None = None,
        passphrase: str | None = None,
    ) -> None:
        _require_cryptography()
        if bool(key) == bool(passphrase):
            raise VaultError("Open the vault with exactly one of key= or passphrase=.")
        self.path = Path(path).expanduser()
        self._key = key.encode("ascii") if isinstance(key, str) else key
        self._passphrase = passphrase
        self._fernet: Any = None

    # -- crypto plumbing ----------------------------------------------------
    def _read_header(self) -> dict[str, Any]:
        if not self.path.exists():
            return {}
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise VaultError(f"Vault file {self.path} is unreadable: {exc}") from exc
        if not isinstance(data, dict) or data.get("version") != VAULT_VERSION:
            raise VaultError(f"Vault file {self.path} has an unsupported format.")
        return data

    def _cipher(self, header: dict[str, Any]) -> Any:
        if self._fernet is not None:
            return self._fernet
        if self._key is not None:
            try:
                self._fernet = Fernet(self._key)
            except (ValueError, TypeError) as exc:
                raise VaultError(
                    "VISION_VAULT_KEY is not a valid Fernet key. Generate one "
                    "with: python -m vision --vault-init"
                ) from exc
            return self._fernet
        salt_b64 = header.get("salt")
        salt = base64.b64decode(salt_b64) if salt_b64 else os.urandom(16)
        self._pending_salt = salt
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=int(header.get("iterations", _PBKDF2_ITERATIONS)),
        )
        assert self._passphrase is not None
        derived = base64.urlsafe_b64encode(kdf.derive(self._passphrase.encode("utf-8")))
        self._fernet = Fernet(derived)
        return self._fernet

    def _load(self) -> dict[str, str]:
        header = self._read_header()
        if not header:
            return {}
        ciphertext = header.get("ciphertext")
        if not isinstance(ciphertext, str):
            raise VaultError(f"Vault file {self.path} is missing its ciphertext.")
        try:
            plaintext = self._cipher(header).decrypt(ciphertext.encode("ascii"))
        except InvalidToken as exc:
            raise VaultError(
                "Could not decrypt the vault — wrong vault key/passphrase, "
                "or the file is corrupted."
            ) from exc
        data = json.loads(plaintext.decode("utf-8"))
        if not isinstance(data, dict):
            raise VaultError(f"Vault file {self.path} has an unsupported format.")
        return {str(k): str(v) for k, v in data.items()}

    def _save(self, secrets: dict[str, str]) -> None:
        header = self._read_header()
        cipher = self._cipher(header)
        payload: dict[str, Any] = {
            "version": VAULT_VERSION,
            "ciphertext": cipher.encrypt(
                json.dumps(secrets, sort_keys=True).encode("utf-8")
            ).decode("ascii"),
        }
        if self._passphrase is not None:
            salt = getattr(self, "_pending_salt", None) or os.urandom(16)
            payload["kdf"] = "pbkdf2-hmac-sha256"
            payload["iterations"] = _PBKDF2_ITERATIONS
            payload["salt"] = base64.b64encode(salt).decode("ascii")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(dir=str(self.path.parent), prefix=".vault-")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(payload, handle, indent=2)
                handle.write("\n")
            os.chmod(tmp_name, 0o600)
            os.replace(tmp_name, self.path)
        except BaseException:
            Path(tmp_name).unlink(missing_ok=True)
            raise

    # -- public API -----------------------------------------------------------
    def get(self, name: str) -> str | None:
        return self._load().get(_validate_name(name))

    def set(self, name: str, value: str) -> None:
        _validate_name(name)
        if not value:
            raise VaultError(f"Refusing to store an empty value for {name}.")
        secrets = self._load()
        secrets[name] = value
        self._save(secrets)

    def delete(self, name: str) -> bool:
        _validate_name(name)
        secrets = self._load()
        if name not in secrets:
            return False
        del secrets[name]
        self._save(secrets)
        return True

    def names(self) -> list[str]:
        """Names only — values never leave through listing/status paths."""
        return sorted(self._load())

    def __contains__(self, name: str) -> bool:
        return _validate_name(name) in self._load()


# -- key resolution: env first, then OS keyring ------------------------------

def _default_keyring_get(service: str, username: str) -> str | None:
    """Read from the OS keyring if the optional package/backend exists."""
    try:
        keyring = importlib.import_module("keyring")
        value = keyring.get_password(service, username)
    except Exception:
        return None  # no package, no backend, locked keyring: env fallback
    return str(value) if value else None


def store_vault_key_in_keyring(key: str) -> bool:
    """Store the vault key in the OS keyring; False if unavailable."""
    try:
        keyring = importlib.import_module("keyring")
        keyring.set_password(KEYRING_SERVICE, KEYRING_VAULT_KEY_USERNAME, key)
    except Exception:
        return False
    return True


def open_vault_if_configured(
    path: Path,
    environ: Mapping[str, str],
    *,
    keyring_get: KeyringGet | None = None,
) -> EncryptedVault | None:
    """Open the vault at ``path`` if a key/passphrase is available.

    Key order: ``VISION_VAULT_KEY`` env -> OS keyring ->
    ``VISION_VAULT_PASSPHRASE`` env. Returns ``None`` when no key material
    is configured at all (env-only mode keeps working). A wrong key raises
    :class:`VaultError` on first read rather than silently booting keyless.
    """
    key = environ.get("VISION_VAULT_KEY") or None
    if key is None:
        getter = keyring_get or _default_keyring_get
        key = getter(KEYRING_SERVICE, KEYRING_VAULT_KEY_USERNAME)
    if key:
        return EncryptedVault(path, key=key)
    passphrase = environ.get("VISION_VAULT_PASSPHRASE") or None
    if passphrase:
        return EncryptedVault(path, passphrase=passphrase)
    return None


class LayeredSecrets:
    """Resolve a secret: environment -> encrypted vault -> OS keyring.

    ``source()`` reports where a secret *would* come from without exposing
    its value, for status output.
    """

    def __init__(
        self,
        environ: Mapping[str, str],
        vault: EncryptedVault | None = None,
        *,
        keyring_get: KeyringGet | None = None,
    ) -> None:
        self._environ = environ
        self._vault = vault
        self._keyring_get = keyring_get or _default_keyring_get

    def get(self, name: str) -> str | None:
        _validate_name(name)
        value = self._environ.get(name)
        if value:
            return value
        if self._vault is not None:
            value = self._vault.get(name)
            if value:
                return value
        return self._keyring_get(KEYRING_SERVICE, name)

    def source(self, name: str) -> str | None:
        _validate_name(name)
        if self._environ.get(name):
            return "env"
        if self._vault is not None and name in self._vault:
            return "vault"
        if self._keyring_get(KEYRING_SERVICE, name):
            return "keyring"
        return None


def migrate_from_env(
    vault: EncryptedVault,
    environ: Mapping[str, str],
    names: tuple[str, ...] = KNOWN_SECRET_NAMES,
    *,
    overwrite: bool = False,
) -> list[str]:
    """Copy known secrets from the environment into the vault.

    Returns the migrated *names* only. Existing vault entries are kept
    unless ``overwrite`` is set. The caller deletes the plaintext copies
    from ``.env`` afterwards — migration never edits ``.env`` itself.
    """
    migrated: list[str] = []
    existing = set(vault.names())
    for name in names:
        value = environ.get(name)
        if not value:
            continue
        if name in existing and not overwrite:
            continue
        vault.set(name, value)
        migrated.append(name)
    return migrated


def redact(text: str, values: list[str | None]) -> str:
    """Replace every known secret value in ``text`` with ``[redacted]``."""
    for value in values:
        if value:
            text = text.replace(value, "[redacted]")
    return text
