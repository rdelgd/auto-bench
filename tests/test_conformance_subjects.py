"""The in-process governance subject, held to Logical Assembly's governance-decision suite."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

import pytest

from lasm_core import conformance_fixtures as cf
from lasm_core.conformance_subjects import InProcessGovernance

SUITE = json.loads((Path(__file__).parent / "conformance" / "governance-decision.json").read_text(encoding="utf-8"))
GIVEN = SUITE["cases"][0]["given"]
RETIRE = {
    "decision_id": "decision-9",
    "application_id": "app-registered",
    "action": "agent.retire",
    "resource": {"kind": "agent", "workspace_id": "ws-a", "agent_id": "agent-1"},
    "requested_by": "owner",
    "requested_at": "2026-11-20T00:00:00Z",
}


def _run(document: dict[str, Any], subject: str = "lasm-core") -> dict[str, cf.CaseResult]:
    assert cf.validate_fixture_file(document)["findings"] == []
    return {result["caseId"]: result for result in cf.run_in_process(document, subject, InProcessGovernance.for_case)}


def test_the_converted_django_suite_passes_in_process() -> None:
    results = _run(SUITE)
    assert len(results) == 9
    assert {case: result["result"] for case, result in results.items() if result["result"] != "pass"} == {}


def test_behavioral_deviations_as_case_scope_make_cases_not_applicable() -> None:
    """The form proposed to nuveris for its five path-"" deviations."""
    document = copy.deepcopy(SUITE)
    for deviation in document["deviations"]:
        if deviation["path"] == "":
            deviation["scope"] = "case"
            del deviation["path"], deviation["observed"]
    behavioral = {d["case"] for d in document["deviations"] if d.get("scope") == "case"}
    results = _run(document, "django")
    assert behavioral and {case for case, result in results.items() if result["result"] == "not-applicable"} == behavioral
    assert results[next(iter(behavioral))]["deviationsApplied"][0].startswith("case: ")
    assert all(result["result"] == "pass" for result in _run(document).values())


def _case(case_id: str, *steps: dict[str, Any], **given: Any) -> dict[str, Any]:
    return {"id": case_id, "description": case_id, "given": {**GIVEN, **given}, "steps": list(steps)}


PENDING = {
    **{key: SUITE[key] for key in ("format", "formatVersion", "suite", "source")},
    "cases": [
        _case(
            "missing-or-wrong-credential-is-unauthorized",
            {"call": "decide", "input": RETIRE, "credential": "none", "expect": {"outcome": "unauthorized"}},
            {"call": "decide", "input": RETIRE, "credential": "wrong", "expect": {"outcome": "unauthorized"}},
            {"call": "decide", "input": RETIRE, "expect": {"outcome": "ok", "body": {"$partial": {"decision": "allow"}}}},
        ),
        _case("not-ready-is-unavailable", {"call": "decide", "input": RETIRE, "expect": {"outcome": "unavailable"}}, subjectState="not-ready"),
        _case("malformed-request-is-invalid", {"call": "decide", "rawBody": "{not json", "expect": {"outcome": "invalid"}}),
    ],
}


def test_the_three_pending_cases_in_the_proposed_format() -> None:
    assert {case: result["result"] for case, result in _run(PENDING).items()} == {
        "missing-or-wrong-credential-is-unauthorized": "pass",
        "not-ready-is-unavailable": "pass",
        "malformed-request-is-invalid": "pass",
    }


def test_a_finding_matched_by_code_alone() -> None:
    governance = InProcessGovernance(GIVEN)
    observed = governance({"step": 0, "call": "accept-policy", "input": {"policy_id": "paseo-core.agent.retire", "binding": "paseo-core", "action": "agent.retire", "decision": "deny", "accepted_by": "x"}})
    assert observed["outcome"] == "invalid"
    expected = {"accepted": False, "findings": [{"$partial": {"code": "policy.reason_required"}}]}
    assert cf.match_body(expected, observed["body"], "body", {}) is None
    assert cf.match_body({"accepted": False, "findings": [{"code": "policy.reason_required"}]}, observed["body"], "body", {}) is not None


@pytest.mark.parametrize(
    ("step", "code"),
    [
        ({"call": "decide", "expect": {"outcome": "invalid"}}, "fixture.input_or_raw_body"),
        ({"call": "decide", "input": {}, "rawBody": "{}", "expect": {"outcome": "invalid"}}, "fixture.input_or_raw_body"),
        ({"call": "decide", "input": {}, "credential": " ", "expect": {"outcome": "invalid"}}, "fixture.required"),
        ({"call": "decide", "input": {}, "expect": {"outcome": "ok", "body": {"$partial": 3}}}, "fixture.invalid_matcher"),
    ],
)
def test_new_step_fields_are_validated(step: dict[str, Any], code: str) -> None:
    document = {**PENDING, "cases": [_case("x", step)]}
    assert [item["code"] for item in cf.validate_fixture_file(document)["findings"]] == [code]


def test_deviation_scopes_are_validated() -> None:
    base = {"subject": "django", "case": "x", "reason": "r"}
    document = {**PENDING, "cases": [_case("x", {"call": "decide", "input": RETIRE, "expect": {"outcome": "ok"}})]}
    for deviation, codes in [
        ({**base, "scope": "case"}, []),
        ({**base, "scope": "case", "path": "/basis", "observed": 1}, ["fixture.invalid_deviation"]),
        (base, ["fixture.invalid_deviation"]),
        ({**base, "path": "", "observed": 1}, []),
    ]:
        assert [item["code"] for item in cf.validate_fixture_file({**document, "deviations": [deviation]})["findings"]] == codes


def test_governance_ledger_is_a_suite() -> None:
    document = {**PENDING, "suite": "governance-ledger", "cases": [_case("x", {"call": "read-stream", "input": {"stream_id": "application:app-registered"}, "expect": {"outcome": "ok"}})]}
    assert cf.validate_fixture_file(document)["findings"] == []


def test_read_rules_is_unsupported_until_the_api_defines_it() -> None:
    assert InProcessGovernance(GIVEN)({"step": 0, "call": "read-rules", "input": {}}) == {"outcome": "unsupported"}


def test_pinekin_permits_over_the_wire() -> None:
    governance = InProcessGovernance({"applications": [{"application_id": "pinekin-game", "state": "active"}]})
    terms = [{"fact": "applicant.trade_token", "op": "eq", "value": True}, {"fact": "stall.plots", "op": "le", "value": 2}]
    base = {"binding": "pinekin", "action": "permit.issue", "jurisdiction": "pinewick-hollow", "authority": "Pinewick Hollow Market Council", "text": "t", "accepted_by": "pinekin-game"}
    accepted = [
        governance({"step": 0, "call": "accept-policy", "input": {**base, "policy_id": "pinekin.permit.issue.pinewick-hollow", "edition": 1, "valid_from": 0, "terms": {"allowWhen": terms, "denyReason": "base"}}}),
        governance({"step": 1, "call": "accept-policy", "input": {**base, "policy_id": "pinekin.permit.issue.pinewick-hollow", "edition": 2, "valid_from": 40, "supersedes": 1, "terms": {"allowWhen": [*terms, {"fact": "applicant.hearth_inspected", "op": "eq", "value": True}], "denyReason": "hearth"}}}),
    ]
    assert [observation["body"]["stream_version"] for observation in accepted] == [1, 2]  # type: ignore[index, call-overload]
    stale = governance({"step": 1, "call": "accept-policy", "input": {**base, "policy_id": "pinekin.permit.issue.pinewick-hollow", "edition": 2, "valid_from": 41, "supersedes": 1, "terms": {"allowWhen": [], "denyReason": "x"}}})
    assert stale["outcome"] == "invalid"
    request = {
        "decision_id": "p-1",
        "application_id": "pinekin-game",
        "action": "pinekin.permit.issue",
        "resource": {"jurisdiction": "pinewick-hollow", "world_tick": 42, "facts": {"applicant.trade_token": True, "applicant.hearth_inspected": False, "stall.plots": 2}},
        "cited_policy": {"stream_id": "policy:pinekin.permit.issue.pinewick-hollow", "stream_version": 1},
        "requested_by": "game",
        "requested_at": "2026-12-03T10:00:00Z",
    }
    assert governance({"step": 2, "call": "decide", "input": request}) == {
        "outcome": "ok",
        "body": {
            "decision_id": "p-1",
            "decision": "deny",
            "basis": "rule",
            "reason": "hearth",
            "policy": {"stream_id": "policy:pinekin.permit.issue.pinewick-hollow", "stream_version": 2},
            "projection_position": None,
            "stale": True,
        },
    }
    assert governance({"step": 3, "call": "decide", "input": {**request, "cited_policy": {"stream_id": "x"}, "decision_id": "p-2"}})["outcome"] == "invalid"
