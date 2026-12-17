"""GitHub connector — Vision's first Phase 2 connector (issue #4).

Official GitHub REST API only. Read path first (repo + issues, works
unauthenticated for public repos); writes (issue, issue comment) are
declared OUTBOUND in the manifest, so the registry runs them only after
the approval gate says yes, and they require a token.

Token: a fine-grained personal access token scoped to exactly the repos
Vision may touch, supplied via the secrets vault / ``GITHUB_TOKEN`` env
(issue #3) — never in code, never logged, redacted from error messages.
Setup: ``docs/connectors.md``.

The HTTP transport is injectable so tests run fully offline against
mocked API responses; the default transport is stdlib ``urllib``.
"""
from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from collections.abc import Callable
from typing import Any

from ..gates import Action
from ..secrets import redact
from .base import Connector, ConnectorAction, ConnectorError, ConnectorManifest

#: (method, url, headers, body_bytes) -> (status, parsed_json)
Transport = Callable[[str, str, dict[str, str], "bytes | None"], "tuple[int, Any]"]

_SEGMENT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")

MANIFEST = ConnectorManifest(
    name="github",
    service="GitHub",
    description="Read repos/issues and, with approval, open issues and comments "
                "through the official GitHub REST API.",
    permissions=(
        "fine-grained token, selected repositories only",
        "Contents: read",
        "Issues: read and write (write actions stay approval-gated)",
        "Metadata: read",
    ),
    actions=(
        ConnectorAction("get_repo", Action.READ, "Fetch repository metadata."),
        ConnectorAction("list_issues", Action.READ, "List a repository's issues."),
        ConnectorAction("create_issue", Action.OUTBOUND,
                        "Open an issue (approval-gated write)."),
        ConnectorAction("create_issue_comment", Action.OUTBOUND,
                        "Comment on an issue (approval-gated write)."),
    ),
    official_api=True,
    docs="docs/connectors.md",
)


def _urllib_transport(
    method: str, url: str, headers: dict[str, str], body: bytes | None
) -> tuple[int, Any]:
    request = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        try:
            return exc.code, json.loads(raw)
        except json.JSONDecodeError:
            return exc.code, {"message": raw[:200]}
    except urllib.error.URLError as exc:
        raise ConnectorError(f"GitHub API unreachable: {exc.reason}") from exc


class GitHubConnector(Connector):
    manifest = MANIFEST

    def __init__(
        self,
        token: str | None = None,
        *,
        transport: Transport | None = None,
        base_url: str = "https://api.github.com",
    ) -> None:
        self._token = token or None
        self._transport = transport or _urllib_transport
        self._base_url = base_url.rstrip("/")

    def health(self) -> dict[str, Any]:
        return {"name": self.manifest.name, "configured": True,
                "token_configured": bool(self._token)}

    # -- plumbing -------------------------------------------------------------
    @staticmethod
    def _segment(value: str, label: str) -> str:
        if not _SEGMENT_RE.match(value or ""):
            raise ConnectorError(f"Invalid GitHub {label}: {value!r}.")
        return value

    def _request(self, method: str, path: str, payload: dict[str, Any] | None = None) -> Any:
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "vision-personal-ai",
        }
        if self._token:
            headers["Authorization"] = f"Bearer {self._token}"
        body = json.dumps(payload).encode("utf-8") if payload is not None else None
        if body is not None:
            headers["Content-Type"] = "application/json"
        status, data = self._transport(method, f"{self._base_url}{path}", headers, body)
        if status >= 400:
            message = ""
            if isinstance(data, dict):
                message = str(data.get("message", ""))
            raise ConnectorError(redact(
                f"GitHub API {method} {path} failed with HTTP {status}"
                + (f": {message}" if message else ""),
                [self._token],
            ))
        return data

    def _require_token(self, action_name: str) -> None:
        if not self._token:
            raise ConnectorError(
                f"github.{action_name} is a write and needs a token: store a "
                "fine-grained token as GITHUB_TOKEN in the vault or env "
                "(see docs/connectors.md)."
            )

    # -- actions ----------------------------------------------------------------
    def execute(self, action_name: str, **kwargs: Any) -> Any:
        self.manifest.action_named(action_name)  # undeclared actions stop here
        owner = self._segment(str(kwargs.get("owner", "")), "owner")
        repo = self._segment(str(kwargs.get("repo", "")), "repo")
        base = f"/repos/{owner}/{repo}"

        if action_name == "get_repo":
            data = self._request("GET", base)
            return {
                "full_name": data.get("full_name"),
                "description": data.get("description"),
                "default_branch": data.get("default_branch"),
                "open_issues": data.get("open_issues_count"),
                "private": data.get("private"),
                "html_url": data.get("html_url"),
            }
        if action_name == "list_issues":
            state = str(kwargs.get("state", "open"))
            if state not in ("open", "closed", "all"):
                raise ConnectorError(f"Invalid issue state: {state!r}.")
            data = self._request("GET", f"{base}/issues?state={state}&per_page=30")
            return [
                {"number": item.get("number"), "title": item.get("title"),
                 "state": item.get("state"), "html_url": item.get("html_url")}
                for item in data
                if isinstance(item, dict) and "pull_request" not in item
            ]
        if action_name == "create_issue":
            self._require_token(action_name)
            title = str(kwargs.get("title", "")).strip()
            if not title:
                raise ConnectorError("github.create_issue needs a non-empty title.")
            data = self._request("POST", f"{base}/issues",
                                 {"title": title, "body": str(kwargs.get("body", ""))})
            return {"number": data.get("number"), "html_url": data.get("html_url")}
        if action_name == "create_issue_comment":
            self._require_token(action_name)
            number = kwargs.get("issue_number")
            body = str(kwargs.get("body", "")).strip()
            if not isinstance(number, int) or number <= 0:
                raise ConnectorError("github.create_issue_comment needs issue_number > 0.")
            if not body:
                raise ConnectorError("github.create_issue_comment needs a non-empty body.")
            data = self._request("POST", f"{base}/issues/{number}/comments",
                                 {"body": body})
            return {"id": data.get("id"), "html_url": data.get("html_url")}
        raise ConnectorError(f"Unimplemented github action: {action_name!r}.")
