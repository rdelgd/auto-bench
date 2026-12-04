"""Logical Assembly's governance suites over HTTP, with D-018 provisioning, against the in-process subject."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
import uuid
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest

from auto_bench_runner.governance import GovernanceInstance, conformance_instance, run_suite
from fake_governance import MANAGEMENT, serve

CONFORMANCE = Path(__file__).parents[2] / "tests" / "conformance"
DECISION: dict[str, Any] = json.loads((CONFORMANCE / "governance-decision.json").read_text(encoding="utf-8"))
LEDGER: dict[str, Any] = json.loads((CONFORMANCE / "governance-ledger.json").read_text(encoding="utf-8"))


def _provision(endpoint: str, bearer: str = MANAGEMENT) -> Any:
    def provision(case: Mapping[str, Any]) -> GovernanceInstance | None:
        return conformance_instance(endpoint, bearer, f"conformance-{case['id']}-{uuid.uuid4().hex[:6]}")

    return provision


def test_both_suites_pass_over_http_with_d018_provisioning() -> None:
    with serve() as endpoint:
        for suite, count in ((DECISION, 12), (LEDGER, 11)):
            results = run_suite(suite, "in-process-over-http", _provision(endpoint))
            assert len(results) == count
            assert [(r["caseId"], r.get("difference")) for r in results if r["result"] != "pass"] == []


def test_a_wrong_management_bearer_is_cannot_tell() -> None:
    with serve() as endpoint:
        results = run_suite({**DECISION, "cases": DECISION["cases"][:2]}, "x", _provision(endpoint, "not-the-management-bearer"))
    assert [r["result"] for r in results] == ["cannot-tell", "cannot-tell"]


def test_only_conformance_instances_are_ever_managed() -> None:
    with pytest.raises(PermissionError, match="D-018"):
        conformance_instance("https://lasm.example", MANAGEMENT, "lasm-pinekin")
    real = GovernanceInstance("https://lasm.example/i/lasm-pinekin", {"management": MANAGEMENT})
    with pytest.raises(PermissionError, match="lasm-pinekin"):
        real.manage("config", {"revision": 9, "policy_streams": []})
    with pytest.raises(PermissionError, match="lasm-pinekin"):
        real({"step": 0, "call": "put-application", "input": {"application_id": "pinekin-game", "status": "retired", "revision": 9}})
    with pytest.raises(PermissionError):
        real.seed({"applications": [{"application_id": "x", "state": "active"}]})


def test_pythons_default_user_agent_would_be_refused() -> None:
    with serve() as endpoint:
        with pytest.raises(urllib.error.HTTPError) as refused:
            urllib.request.urlopen(f"{endpoint}/i/conformance-x/recorded/policy:p")
    assert refused.value.code == 403
