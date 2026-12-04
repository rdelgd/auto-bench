"""Logical Assembly's governance suites, driven over HTTP against the in-process subject."""

from __future__ import annotations

import itertools
import json
import urllib.request
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from auto_bench_runner.governance import GovernanceInstance, run_suite
from fake_governance import CREDENTIALS, serve

CONFORMANCE = Path(__file__).parents[2] / "tests" / "conformance"
DECISION: dict[str, Any] = json.loads((CONFORMANCE / "governance-decision.json").read_text(encoding="utf-8"))
LEDGER: dict[str, Any] = json.loads((CONFORMANCE / "governance-ledger.json").read_text(encoding="utf-8"))
_ids = itertools.count()


def _provisioner(endpoint: str, not_ready: bool = True) -> Any:
    def provision(case: Mapping[str, Any]) -> GovernanceInstance | None:
        wants_not_ready = case.get("given", {}).get("subjectState") == "not-ready"
        if wants_not_ready and not not_ready:
            return None
        prefix = "not-ready-" if wants_not_ready else "case-"
        return GovernanceInstance(f"{endpoint}/i/{prefix}{next(_ids)}", CREDENTIALS)

    return provision


def test_both_suites_pass_over_http() -> None:
    with serve() as endpoint:
        for suite, count in ((DECISION, 12), (LEDGER, 11)):
            results = run_suite(suite, "in-process-over-http", _provisioner(endpoint))
            assert len(results) == count
            assert [(r["caseId"], r.get("difference")) for r in results if r["result"] != "pass"] == []


def test_a_state_the_subject_cannot_provide_is_cannot_tell() -> None:
    with serve() as endpoint:
        results = run_suite(DECISION, "no-not-ready", _provisioner(endpoint, not_ready=False))
    assert {r["caseId"]: r["result"] for r in results if r["result"] != "pass"} == {"not-ready-is-unavailable": "cannot-tell"}


def test_failed_seeding_is_cannot_tell() -> None:
    with serve() as endpoint:
        broken = {**CREDENTIALS, "management": "not-the-management-bearer"}
        (result, *_) = run_suite({**DECISION, "cases": DECISION["cases"][:1]}, "x", lambda case: GovernanceInstance(f"{endpoint}/i/case-{next(_ids)}", broken))
    assert result["result"] == "cannot-tell"


def test_pythons_default_user_agent_would_be_refused() -> None:
    with serve() as endpoint:
        request = urllib.request.Request(f"{endpoint}/i/x/recorded/policy:p")
        try:
            urllib.request.urlopen(request)
            refused = False
        except urllib.error.HTTPError as error:
            refused = error.code == 403
    assert refused
