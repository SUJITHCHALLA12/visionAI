"""Engineering -> Tester chain: Tester evidence can block 'done'."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from .connectors import ConnectorRegistry


@dataclass(frozen=True)
class ChainResult:
    task: str
    engineering: str
    tester: dict[str, Any] | None
    approved: bool
    verdict: str


def run_engineering_tester(
    task: str,
    engineering: Callable[[str], str],
    connectors: ConnectorRegistry,
    test_argv: list[str] | None = None,
) -> ChainResult:
    """Engineering builds, Tester verifies by running test_argv via Shell.

    No test command means no evidence, so Tester vetoes the done claim.
    A denied shell gate also vetoes (evidence could not be gathered).
    """
    output = engineering(task)
    if not test_argv:
        return ChainResult(task, output, None, False,
                           "vetoed: no test evidence supplied")
    try:
        evidence = connectors.run("shell", "run", argv=test_argv)
    except Exception as exc:  # gate denial or run failure = no evidence
        return ChainResult(task, output, {"error": str(exc)}, False,
                           f"vetoed: tester could not run tests ({exc})")
    ok = evidence.get("returncode") == 0 and not evidence.get("timed_out")
    return ChainResult(task, output, evidence, ok,
                       "approved: tests passed" if ok else "vetoed: tests failed")
