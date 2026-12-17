"""Secrets vault (issue #3): encrypted at rest, env migration, redaction.

All values here are obvious test fixtures, never real credentials.
"""
from __future__ import annotations

import os
import stat
import tempfile
import unittest
from pathlib import Path

from vision.config import Settings, SettingsError
from vision.secrets import (
    EncryptedVault,
    LayeredSecrets,
    VaultError,
    generate_vault_key,
    migrate_from_env,
    open_vault_if_configured,
    redact,
)

FAKE = "test-value-not-a-real-secret"


class VaultTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "vault.json"
        self.key = generate_vault_key()

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_roundtrip_names_and_delete(self) -> None:
        vault = EncryptedVault(self.path, key=self.key)
        vault.set("OPENAI_API_KEY", FAKE)
        vault.set("GITHUB_TOKEN", "ghp_test_fixture")
        reopened = EncryptedVault(self.path, key=self.key)
        self.assertEqual(reopened.get("OPENAI_API_KEY"), FAKE)
        self.assertEqual(reopened.names(), ["GITHUB_TOKEN", "OPENAI_API_KEY"])
        self.assertIn("GITHUB_TOKEN", reopened)
        self.assertTrue(reopened.delete("GITHUB_TOKEN"))
        self.assertFalse(reopened.delete("GITHUB_TOKEN"))
        self.assertIsNone(reopened.get("GITHUB_TOKEN"))

    def test_plaintext_never_touches_disk(self) -> None:
        vault = EncryptedVault(self.path, key=self.key)
        vault.set("OPENAI_API_KEY", FAKE)
        on_disk = self.path.read_text(encoding="utf-8")
        self.assertNotIn(FAKE, on_disk)
        self.assertNotIn("OPENAI_API_KEY", on_disk)
        self.assertNotIn(self.key, on_disk)

    @unittest.skipIf(os.name != "posix", "POSIX permissions only")
    def test_vault_file_is_owner_only(self) -> None:
        EncryptedVault(self.path, key=self.key).set("GITHUB_TOKEN", FAKE)
        self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o600)

    def test_wrong_key_fails_loudly(self) -> None:
        EncryptedVault(self.path, key=self.key).set("GITHUB_TOKEN", FAKE)
        wrong = EncryptedVault(self.path, key=generate_vault_key())
        with self.assertRaises(VaultError):
            wrong.get("GITHUB_TOKEN")

    def test_passphrase_mode_roundtrip_and_wrong_passphrase(self) -> None:
        vault = EncryptedVault(self.path, passphrase="correct horse fixture")
        vault.set("TELEGRAM_BOT_TOKEN", FAKE)
        reopened = EncryptedVault(self.path, passphrase="correct horse fixture")
        self.assertEqual(reopened.get("TELEGRAM_BOT_TOKEN"), FAKE)
        with self.assertRaises(VaultError):
            EncryptedVault(self.path, passphrase="wrong fixture").names()

    def test_exactly_one_of_key_or_passphrase(self) -> None:
        with self.assertRaises(VaultError):
            EncryptedVault(self.path)
        with self.assertRaises(VaultError):
            EncryptedVault(self.path, key=self.key, passphrase="x")

    def test_invalid_names_and_empty_values_rejected(self) -> None:
        vault = EncryptedVault(self.path, key=self.key)
        for bad in ("lowercase", "HAS SPACE", "9LIVES", ""):
            with self.subTest(name=bad), self.assertRaises(VaultError):
                vault.set(bad, FAKE)
        with self.assertRaises(VaultError):
            vault.set("GITHUB_TOKEN", "")

    def test_migrate_from_env_copies_known_and_skips_rest(self) -> None:
        vault = EncryptedVault(self.path, key=self.key)
        vault.set("GITHUB_TOKEN", "already-in-vault")
        environ = {
            "OPENAI_API_KEY": FAKE,
            "GITHUB_TOKEN": "env-copy-should-not-overwrite",
            "VISION_LOCAL_API_KEY": "",
            "UNRELATED": "ignored",
        }
        migrated = migrate_from_env(vault, environ)
        self.assertEqual(migrated, ["OPENAI_API_KEY"])
        self.assertEqual(vault.get("GITHUB_TOKEN"), "already-in-vault")
        self.assertEqual(
            migrate_from_env(vault, environ, overwrite=True),
            ["OPENAI_API_KEY", "GITHUB_TOKEN"],
        )

    def test_open_vault_if_configured_key_sources(self) -> None:
        self.assertIsNone(open_vault_if_configured(self.path, {},
                                                   keyring_get=lambda s, u: None))
        from_env = open_vault_if_configured(
            self.path, {"VISION_VAULT_KEY": self.key},
            keyring_get=lambda s, u: None)
        self.assertIsNotNone(from_env)
        from_keyring = open_vault_if_configured(
            self.path, {}, keyring_get=lambda s, u: self.key)
        self.assertIsNotNone(from_keyring)
        from_passphrase = open_vault_if_configured(
            self.path, {"VISION_VAULT_PASSPHRASE": "fixture"},
            keyring_get=lambda s, u: None)
        self.assertIsNotNone(from_passphrase)

    def test_layered_precedence_env_then_vault_then_keyring(self) -> None:
        vault = EncryptedVault(self.path, key=self.key)
        vault.set("OPENAI_API_KEY", "from-vault")
        keyring_values = {"OPENAI_API_KEY": "from-keyring",
                          "GITHUB_TOKEN": "keyring-only"}
        layered = LayeredSecrets(
            {"OPENAI_API_KEY": "from-env"}, vault,
            keyring_get=lambda s, u: keyring_values.get(u))
        self.assertEqual(layered.get("OPENAI_API_KEY"), "from-env")
        self.assertEqual(layered.source("OPENAI_API_KEY"), "env")
        self.assertEqual(layered.get("GITHUB_TOKEN"), "keyring-only")
        self.assertEqual(layered.source("GITHUB_TOKEN"), "keyring")
        no_env = LayeredSecrets({}, vault,
                                keyring_get=lambda s, u: keyring_values.get(u))
        self.assertEqual(no_env.get("OPENAI_API_KEY"), "from-vault")
        self.assertEqual(no_env.source("OPENAI_API_KEY"), "vault")
        self.assertIsNone(no_env.source("TELEGRAM_BOT_TOKEN"))

    def test_redact_removes_every_known_value(self) -> None:
        text = f"key={FAKE} token=ghp_fixture end"
        self.assertEqual(redact(text, [FAKE, "ghp_fixture", None, ""]),
                         "key=[redacted] token=[redacted] end")


class SettingsVaultFallbackTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.key = generate_vault_key()
        self.vault_path = self.base / "vault.json"
        vault = EncryptedVault(self.vault_path, key=self.key)
        vault.set("OPENAI_API_KEY", "vault-openai-fixture")
        vault.set("GITHUB_TOKEN", "vault-github-fixture")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _env(self, **extra: str) -> dict[str, str]:
        env = {"VISION_VAULT_PATH": str(self.vault_path),
               "VISION_VAULT_KEY": self.key}
        env.update(extra)
        return env

    def test_vault_supplies_keys_missing_from_env(self) -> None:
        settings = Settings.from_env(base=self.base, environ=self._env())
        self.assertEqual(settings.openai_api_key, "vault-openai-fixture")
        self.assertEqual(settings.github_token, "vault-github-fixture")
        self.assertNotIn("vault-openai-fixture", repr(settings))
        self.assertNotIn("vault-github-fixture", repr(settings))

    def test_explicit_env_wins_over_vault(self) -> None:
        settings = Settings.from_env(
            base=self.base,
            environ=self._env(OPENAI_API_KEY="env-openai-fixture"))
        self.assertEqual(settings.openai_api_key, "env-openai-fixture")
        self.assertEqual(settings.github_token, "vault-github-fixture")

    def test_wrong_vault_key_fails_fast(self) -> None:
        with self.assertRaises(SettingsError):
            Settings.from_env(
                base=self.base,
                environ=self._env(VISION_VAULT_KEY=generate_vault_key()))

    def test_no_key_configured_boots_env_only(self) -> None:
        settings = Settings.from_env(
            base=self.base,
            environ={"VISION_VAULT_PATH": str(self.vault_path)})
        self.assertFalse(settings.openai_api_key)


if __name__ == "__main__":
    unittest.main()
