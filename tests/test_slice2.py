"""Slice 2: Files/Shell connectors + Engineering->Tester chain."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

from vision.chain import run_engineering_tester
from vision.connectors import (ConnectorDenied, ConnectorError,
                               ConnectorRegistry, FilesConnector, ShellConnector)
from vision.gates import Gate


def registry(root: Path, ask=None) -> ConnectorRegistry:
    reg = ConnectorRegistry(Gate(ask))
    reg.register(FilesConnector(root))
    reg.register(ShellConnector(root))
    return reg


class FilesTests(unittest.TestCase):
    def test_write_read_list_and_escape_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            reg = registry(Path(tmp))
            reg.run("files", "write_file", path="a/b.txt", content="hi")
            self.assertEqual(reg.run("files", "read_file", path="a/b.txt")["content"], "hi")
            self.assertEqual(reg.run("files", "list_dir", path="a"), ["b.txt"])
            with self.assertRaises(ConnectorError):
                reg.run("files", "read_file", path="../secret")
            with self.assertRaises(ConnectorError):
                reg.run("files", "read_file", path="/etc/passwd")


class ShellTests(unittest.TestCase):
    def test_shell_gated_headless_and_runs_after_approval(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            argv = [sys.executable, "-c", "print('ok')"]
            with self.assertRaises(ConnectorDenied):
                registry(Path(tmp)).run("shell", "run", argv=argv)
            result = registry(Path(tmp), ask=lambda a, d: True).run(
                "shell", "run", argv=argv)
            self.assertEqual(result["returncode"], 0)
            self.assertIn("ok", result["stdout"])

    def test_shell_string_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            reg = registry(Path(tmp), ask=lambda a, d: True)
            with self.assertRaises(ConnectorError):
                reg.run("shell", "run", argv="echo hi; rm -rf /")


class ChainTests(unittest.TestCase):
    def test_tester_approves_only_with_passing_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            reg = registry(Path(tmp), ask=lambda a, d: True)
            ok = run_engineering_tester(
                "build", lambda t: "built", reg,
                [sys.executable, "-c", "raise SystemExit(0)"])
            self.assertTrue(ok.approved)
            bad = run_engineering_tester(
                "build", lambda t: "built", reg,
                [sys.executable, "-c", "raise SystemExit(1)"])
            self.assertFalse(bad.approved)
            none = run_engineering_tester("build", lambda t: "built", reg)
            self.assertFalse(none.approved)

    def test_tester_vetoes_when_gate_denies(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            result = run_engineering_tester(
                "build", lambda t: "built", registry(Path(tmp)),
                [sys.executable, "-c", "print(1)"])
            self.assertFalse(result.approved)


if __name__ == "__main__":
    unittest.main()
