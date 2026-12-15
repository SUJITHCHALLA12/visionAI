"""Typed settings: env mapping, validation, and secret redaction."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from vision.config import Settings, SettingsError


class SettingsFromEnvTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_defaults_boot_without_any_key(self) -> None:
        settings = Settings.from_env(base=self.base, environ={})
        self.assertEqual(settings.data_dir, self.base / "data")
        self.assertEqual(settings.cloud_model, "gpt-4o-mini")
        self.assertEqual(settings.local_model, "llama3.1:8b")
        self.assertFalse(settings.fake_model)
        self.assertEqual(settings.monthly_cap_inr, 500.0)

    def test_env_values_are_parsed_and_typed(self) -> None:
        settings = Settings.from_env(base=self.base, environ={
            "OPENAI_API_KEY": "test-key-not-real",
            "VISION_CLOUD_MODEL": "gpt-4o",
            "VISION_LOCAL_BASE_URL": "http://127.0.0.1:11434/v1",
            "VISION_FAKE_MODEL": "yes",
            "VISION_MONTHLY_CAP_INR": "250.5",
            "VISION_USD_INR": "84",
        })
        self.assertEqual(settings.cloud_model, "gpt-4o")
        self.assertTrue(settings.fake_model)
        self.assertEqual(settings.monthly_cap_inr, 250.5)
        self.assertEqual(settings.usd_inr, 84.0)

    def test_dotenv_is_read_but_real_env_wins(self) -> None:
        (self.base / ".env").write_text(
            "VISION_CLOUD_MODEL=from-dotenv\nVISION_LOCAL_MODEL=local-from-dotenv\n",
            encoding="utf-8",
        )
        settings = Settings.from_env(
            base=self.base, environ={"VISION_CLOUD_MODEL": "from-env"})
        self.assertEqual(settings.cloud_model, "from-env")
        self.assertEqual(settings.local_model, "local-from-dotenv")

    def test_invalid_values_fail_fast_with_readable_errors(self) -> None:
        cases = [
            ({"VISION_MONTHLY_CAP_INR": "lots"}, "VISION_MONTHLY_CAP_INR"),
            ({"VISION_MONTHLY_CAP_INR": "-5"}, "VISION_MONTHLY_CAP_INR"),
            ({"VISION_FAKE_MODEL": "maybe"}, "VISION_FAKE_MODEL"),
            ({"VISION_LOCAL_BASE_URL": "not-a-url"}, "VISION_LOCAL_BASE_URL"),
            ({"VISION_USD_INR": "0"}, "VISION_USD_INR"),
        ]
        for environ, name in cases:
            with self.subTest(environ=environ):
                with self.assertRaises(SettingsError) as ctx:
                    Settings.from_env(base=self.base, environ=environ)
                self.assertIn(name, str(ctx.exception))

    def test_secret_fields_are_redacted_in_repr(self) -> None:
        settings = Settings.from_env(base=self.base, environ={
            "OPENAI_API_KEY": "test-key-not-real",
            "VISION_LOCAL_API_KEY": "local-test-key",
        })
        rendered = repr(settings)
        self.assertNotIn("test-key-not-real", rendered)
        self.assertNotIn("local-test-key", rendered)


if __name__ == "__main__":
    unittest.main()
