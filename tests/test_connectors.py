"""Phase 2 connector scaffold (issue #4): gates first, mocked GitHub API.

No network, no real token — the transport is a recording fake.
"""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

from vision.config import Settings
from vision.connectors import (
    ConnectorDenied,
    ConnectorError,
    ConnectorRegistry,
    GitHubConnector,
)
from vision.core import VisionCore
from vision.gates import Action, Gate

TOKEN = "ghp_test_fixture_not_real"


class FakeTransport:
    def __init__(self, status: int = 200, payload: Any = None) -> None:
        self.status = status
        self.payload = payload if payload is not None else {}
        self.calls: list[tuple[str, str, dict[str, str], bytes | None]] = []

    def __call__(self, method: str, url: str, headers: dict[str, str],
                 body: bytes | None) -> tuple[int, Any]:
        self.calls.append((method, url, headers, body))
        return self.status, self.payload


def make_registry(transport: FakeTransport, *, ask: Any = None,
                  token: str | None = TOKEN) -> ConnectorRegistry:
    registry = ConnectorRegistry(Gate(ask))
    registry.register(GitHubConnector(token=token, transport=transport))
    return registry


class ManifestTests(unittest.TestCase):
    def test_manifest_declares_reads_and_gated_writes_official_only(self) -> None:
        manifest = GitHubConnector.manifest
        self.assertTrue(manifest.official_api)
        gates = {a.name: a.action for a in manifest.actions}
        self.assertEqual(gates["get_repo"], Action.READ)
        self.assertEqual(gates["list_issues"], Action.READ)
        self.assertEqual(gates["create_issue"], Action.OUTBOUND)
        self.assertEqual(gates["create_issue_comment"], Action.OUTBOUND)
        self.assertTrue(manifest.permissions)

    def test_undeclared_action_and_unknown_connector_refused(self) -> None:
        registry = make_registry(FakeTransport())
        with self.assertRaises(ConnectorError):
            registry.run("github", "delete_repo", owner="o", repo="r")
        with self.assertRaises(ConnectorError):
            registry.run("whatsapp", "send", owner="o", repo="r")


class GateTests(unittest.TestCase):
    def test_read_runs_headless_write_is_denied_before_transport(self) -> None:
        transport = FakeTransport(payload={"full_name": "o/r"})
        registry = make_registry(transport)  # headless Gate denies writes
        result = registry.run("github", "get_repo", owner="o", repo="r")
        self.assertEqual(result["full_name"], "o/r")
        with self.assertRaises(ConnectorDenied):
            registry.run("github", "create_issue", owner="o", repo="r",
                         title="hi")
        self.assertEqual(len(transport.calls), 1)  # write never reached API

    def test_write_runs_after_approval_and_kill_switch_blocks_it(self) -> None:
        transport = FakeTransport(status=201, payload={"number": 7,
                                                       "html_url": "https://x/7"})
        registry = make_registry(transport, ask=lambda a, d: True)
        result = registry.run("github", "create_issue", owner="o", repo="r",
                              title="Vision was here", body="details")
        self.assertEqual(result["number"], 7)
        registry.gate.kill()
        with self.assertRaises(ConnectorDenied):
            registry.run("github", "create_issue_comment", owner="o", repo="r",
                         issue_number=7, body="again")
        self.assertEqual(len(transport.calls), 1)


class GitHubAdapterTests(unittest.TestCase):
    def test_get_repo_request_shape_and_auth_header(self) -> None:
        transport = FakeTransport(payload={
            "full_name": "SUJITHCHALLA12/visionAI", "description": "brain",
            "default_branch": "main", "open_issues_count": 5,
            "private": False, "html_url": "https://github.com/x/y"})
        connector = GitHubConnector(token=TOKEN, transport=transport)
        result = connector.execute("get_repo", owner="SUJITHCHALLA12",
                                   repo="visionAI")
        method, url, headers, body = transport.calls[0]
        self.assertEqual((method, url),
                         ("GET", "https://api.github.com/repos/SUJITHCHALLA12/visionAI"))
        self.assertEqual(headers["Authorization"], f"Bearer {TOKEN}")
        self.assertEqual(headers["X-GitHub-Api-Version"], "2022-11-28")
        self.assertIsNone(body)
        self.assertEqual(result["open_issues"], 5)

    def test_list_issues_filters_pull_requests(self) -> None:
        transport = FakeTransport(payload=[
            {"number": 3, "title": "vault", "state": "open", "html_url": "u3"},
            {"number": 4, "title": "pr", "state": "open", "html_url": "u4",
             "pull_request": {"url": "x"}},
        ])
        connector = GitHubConnector(transport=transport)  # public read, no token
        issues = connector.execute("list_issues", owner="o", repo="r")
        self.assertEqual([i["number"] for i in issues], [3])
        self.assertNotIn("Authorization", transport.calls[0][2])

    def test_create_issue_comment_payload(self) -> None:
        transport = FakeTransport(status=201, payload={"id": 1, "html_url": "u"})
        connector = GitHubConnector(token=TOKEN, transport=transport)
        connector.execute("create_issue_comment", owner="o", repo="r",
                          issue_number=3, body="approved words")
        method, url, _headers, body = transport.calls[0]
        self.assertEqual(method, "POST")
        self.assertTrue(url.endswith("/repos/o/r/issues/3/comments"))
        assert body is not None
        self.assertEqual(json.loads(body), {"body": "approved words"})

    def test_write_without_token_never_calls_transport(self) -> None:
        transport = FakeTransport()
        connector = GitHubConnector(token=None, transport=transport)
        with self.assertRaises(ConnectorError):
            connector.execute("create_issue", owner="o", repo="r", title="t")
        self.assertEqual(transport.calls, [])

    def test_http_error_redacts_token_even_if_api_echoes_it(self) -> None:
        transport = FakeTransport(status=401,
                                  payload={"message": f"bad credentials {TOKEN}"})
        connector = GitHubConnector(token=TOKEN, transport=transport)
        with self.assertRaises(ConnectorError) as ctx:
            connector.execute("get_repo", owner="o", repo="r")
        self.assertIn("401", str(ctx.exception))
        self.assertNotIn(TOKEN, str(ctx.exception))

    def test_path_injection_and_bad_inputs_rejected(self) -> None:
        connector = GitHubConnector(token=TOKEN, transport=FakeTransport())
        for kwargs in ({"owner": "../etc", "repo": "r"},
                       {"owner": "o", "repo": "r/issues"},
                       {"owner": "", "repo": "r"}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ConnectorError):
                connector.execute("get_repo", **kwargs)
        with self.assertRaises(ConnectorError):
            connector.execute("list_issues", owner="o", repo="r", state="bogus")
        with self.assertRaises(ConnectorError):
            connector.execute("create_issue_comment", owner="o", repo="r",
                              issue_number=0, body="x")


class CoreIntegrationTests(unittest.TestCase):
    def test_core_registers_github_and_logs_gate_decisions_only(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            settings = Settings(data_dir=Path(tmp) / "data", fake_model=True,
                                github_token=TOKEN)
            core = VisionCore(settings)  # headless: writes denied
            names = [m["name"] for m in core.status()["connectors"]]
            self.assertEqual(names, ["files", "shell", "github"])
            self.assertTrue(core.status()["github_token_configured"])
            with self.assertRaises(ConnectorDenied):
                core.run_connector("github", "create_issue", owner="o",
                                   repo="r", title="secret title words")
            log_text = settings.log_path.read_text(encoding="utf-8")
            self.assertIn("connector_call", log_text)
            self.assertNotIn(TOKEN, log_text)
            self.assertNotIn("secret title words", log_text)


if __name__ == "__main__":
    unittest.main()
