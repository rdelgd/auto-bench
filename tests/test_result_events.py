"""evidence.recorded version 3, the shared envelope, and the conformance result events.

The witness evidence below follows patchrig's ``src/witness/events.rs`` (in-vitro-patching
124e140) for its two run kinds: the deterministic episode-conformance check, which has no
adapter, and the offline observer, whose adapter carries only what it has.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator

import lasm_core
from lasm_core import conformance_fixtures as cf
from lasm_core import (
    EnvelopeSubject,
    RecordedEvent,
    conformance_verdict,
    judge_conformance_run,
    project_verdicts,
    validate_ledger_event_data,
)
from lasm_core.conformance_subjects import InProcessGovernance

SCHEMA_DIR = Path(lasm_core.__file__).parent / "schemas" / "ledger"
COMMIT = "a" * 40
ENVELOPE: dict[str, Any] = {
    "subject": {"applicationId": "patchrig-witness-1", "kind": "witness"},
    "episode": {"episodeId": "episode-pinekin-permit-0001", "exportDigest": "sha256:" + "e" * 64},
    "fixture": {"format": "patchrig.episode-export/1", "digest": "sha256:" + "e" * 64, "seed": 42, "provenance": "authored-fictional"},
    "cites": [{"streamId": "application:pinekin-game", "streamVersion": 3}],
}
CHECK_A: dict[str, Any] = {
    "runId": "witness-run-1",
    "attempt": 1,
    "runKind": "episode-conformance",
    "recordsDigest": "sha256:" + "r" * 64,
    "patchrigCommit": COMMIT,
    "claimScope": "Pinekin permit episode 0001",
    "measurements": [{"condition": "amended-rule-applied", "holds": True}, {"applied": 1}],
    **ENVELOPE,
}
OBSERVER: dict[str, Any] = {
    **CHECK_A,
    "runId": "witness-run-2",
    "runKind": "scripted-observer",
    "measurements": [{"kind": "stale-proposal", "seen": 1}],
    "adapter": {"kind": "oracle"},
}


def valid(event_type: str, version: int, data: Any) -> bool:
    schema = json.loads((SCHEMA_DIR / f"{event_type}.v{version}.schema.json").read_text(encoding="utf-8"))
    by_jsonschema = not list(Draft202012Validator(schema).iter_errors(json.loads(json.dumps(data))))
    by_core = validate_ledger_event_data(event_type, version, data)["valid"]
    assert by_jsonschema == by_core, f"validators disagree on {event_type} v{version}"
    return by_core


# --- evidence.recorded version 3 ------------------------------------------------------------


def test_patchrigs_two_run_kinds_are_valid_v3_and_invalid_v2() -> None:
    assert valid("evidence.recorded", 3, CHECK_A)
    assert valid("evidence.recorded", 3, OBSERVER)
    assert not valid("evidence.recorded", 2, CHECK_A)
    assert not valid("evidence.recorded", 2, OBSERVER)


@pytest.mark.parametrize(
    ("change", "ok"),
    [
        (lambda d: d.update(adapter={"kind": "vllm", "model": "m", "host": "h", "served": "2026-12-04", "route": "r"}), True),
        (lambda d: d["fixture"].pop("seed"), True),
        (lambda d: d["fixture"].update(provenance="converted"), True),
        (lambda d: [d.pop(key) for key in ("subject", "episode", "fixture", "cites")], True),
        (lambda d: d.update(adapter={"model": "m"}), False),
        (lambda d: d["adapter" if "adapter" in d else "fixture"].update(served="12/04/2026") if "adapter" in d else d["fixture"].update(provenance="scraped"), False),
        (lambda d: d["fixture"].update(note="free-form"), False),
        (lambda d: d["episode"].pop("exportDigest"), False),
        (lambda d: d.update(cites=[{"stream_id": "application:x", "stream_version": 1}]), False),
        (lambda d: d.update(patchrigCommit="abc"), False),
    ],
)
def test_v3_shape(change: Any, ok: bool) -> None:
    data = copy.deepcopy(CHECK_A)
    change(data)
    assert valid("evidence.recorded", 3, data) is ok


def _event(stream: str, version: int, event_type: str, schema: int, data: Any) -> RecordedEvent:
    return {"streamId": stream, "streamVersion": version, "type": event_type, "schemaVersion": schema, "data": data}


def _verdict(cites: str) -> dict[str, Any]:
    return {
        "runId": "witness-run-1",
        "attempt": 1,
        "claimId": "m3/amended-rule",
        "claim": "the episode applied the amended rule in the stall's jurisdiction",
        "cites": {"streamId": cites, "streamVersion": 1},
        "preregistration": "2026-12-04",
        "scorerVersion": COMMIT,
        "verdict": "holds",
    }


def test_a_v2_verdict_projects_from_v3_evidence_without_an_adapter() -> None:
    events = [
        _event("experiment:witness-run-1", 1, "evidence.recorded", 3, CHECK_A),
        _event("judgement:witness-run-1/a", 1, "verdict.recorded", 2, _verdict("experiment:witness-run-1")),
    ]
    projection = project_verdicts(events)
    assert projection["findings"] == []
    (run,) = projection["runs"]
    assert run["status"] == "current"
    assert "adapter" not in run["current"]  # type: ignore[typeddict-item]
    assert run["current"]["measurement"] == {"streamId": "experiment:witness-run-1", "streamVersion": 1}  # type: ignore[typeddict-item]


def test_an_adapter_scoped_invalidation_leaves_adapter_free_evidence_alone() -> None:
    evidence = _event("experiment:witness-run-1", 1, "evidence.recorded", 3, CHECK_A)
    verdict = _event("judgement:witness-run-1/a", 1, "verdict.recorded", 2, _verdict("experiment:witness-run-1"))
    invalidation = _event(
        "invalidation:oracle",
        1,
        "verdict.invalidated",
        1,
        # Version 1 adapter matches need model and host, so "every oracle run" can't be said yet.
        {"instrument": "oracle", "scope": {"adapters": [{"kind": "oracle", "model": "script", "host": "local"}]}, "cites": {"streamId": "judgement:witness-run-1/a", "streamVersion": 1}, "reason": "oracle bug"},
    )
    projection = project_verdicts([evidence, verdict, invalidation])
    assert [item["code"] for item in projection["findings"]] == ["invalidation.cited_outside_scope"]
    observer = _event("experiment:witness-run-1", 1, "evidence.recorded", 3, {**OBSERVER, "adapter": {"kind": "oracle", "model": "script", "host": "local"}})
    projection = project_verdicts([observer, verdict, invalidation])
    assert projection["findings"] == [] and projection["runs"][0]["status"] == "invalidated"


def test_a_v1_verdict_still_cannot_cite_v3_evidence() -> None:
    verdict = {
        "cellId": "c",
        "attempt": 1,
        "cites": {"streamId": "experiment:witness-run-1", "streamVersion": 1},
        "preregistration": "p",
        "scorerVersion": "s",
        "verdict": "holds",
    }
    projection = project_verdicts([_event("experiment:witness-run-1", 1, "evidence.recorded", 3, CHECK_A), _event("judgement:c", 1, "verdict.recorded", 1, verdict)])
    (cell,) = projection["cells"]
    assert cell["status"] != "current" or projection["findings"]


# --- conformance results --------------------------------------------------------------------

SUITE = json.loads((Path(__file__).parent / "conformance" / "governance-decision.json").read_text(encoding="utf-8"))
SUBJECT: EnvelopeSubject = {"applicationId": "lasm-governance-sandbox", "kind": "governance"}
FIXTURE = {"format": "lasm-conformance-fixtures/1", "digest": "sha256:" + "f" * 64, "provenance": "converted"}


def test_a_real_run_is_observed_and_judged() -> None:
    results = cf.run_in_process(SUITE, "lasm-core", InProcessGovernance.for_case)
    observed = {
        "runId": "conformance-run-1",
        "attempt": 1,
        "suite": "governance-decision",
        "subject": SUBJECT,
        "fixture": FIXTURE,
        "runner": {"name": "auto-bench-runner", "version": "0.1.0"},
        "subjectVersion": "lasm-core 0.9.0",
        "cases": [{"caseId": case["id"], "steps": [{"call": step["call"], "outcome": "ok"} for step in case["steps"]]} for case in SUITE["cases"]],
    }
    assert valid("conformance.observed", 1, observed)
    judged = judge_conformance_run(
        "conformance-run-1",
        1,
        "governance-decision",
        SUBJECT,
        results,
        [{"streamId": "conformance:conformance-run-1", "streamVersion": 1}],
        f"lasm-core {lasm_core.__version__}",
        fixture=FIXTURE,  # type: ignore[arg-type]
    )
    assert valid("conformance.judged", 1, judged)
    assert (judged["verdict"], judged["counts"]) == ("holds", {"pass": 12, "fail": 0, "cannotTell": 0, "notApplicable": 0})
    assert judged["results"][0] == {"caseId": SUITE["cases"][0]["id"], "result": "pass", "subsetSteps": [], "deviationsApplied": []}


def test_a_judgement_carries_differences_and_invariant_failures() -> None:
    failed: cf.CaseResult = {"caseId": "s", "subject": "x", "result": "fail", "stepsObserved": 3, "subsetSteps": [], "deviationsApplied": [], "seed": 7, "difference": {"path": "polls", "message": "skipped"}, "invariantFailures": [{"path": "polls", "message": "skipped"}]}
    judged = judge_conformance_run("r", 1, "ledger-storage", SUBJECT, [failed], [{"streamId": "conformance:r", "streamVersion": 1}], "lasm-core")
    assert valid("conformance.judged", 1, judged)
    assert judged["verdict"] == "fails" and judged["results"][0]["seed"] == 7
    assert not valid("conformance.judged", 1, {**judged, "verdict": "inconclusive"})
    assert not valid("conformance.observed", 1, {"runId": "r"})


@pytest.mark.parametrize(
    ("outcomes", "verdict"),
    [
        (["pass", "pass"], "holds"),
        (["pass", "not-applicable"], "holds"),
        (["pass", "fail", "cannot-tell"], "fails"),
        (["pass", "cannot-tell"], "cannot-tell"),
        (["not-applicable"], "cannot-tell"),
        ([], "cannot-tell"),
    ],
)
def test_conformance_verdict(outcomes: list[str], verdict: str) -> None:
    results = [{"caseId": str(i), "subject": "x", "result": outcome, "stepsObserved": 0, "subsetSteps": [], "deviationsApplied": []} for i, outcome in enumerate(outcomes)]
    assert conformance_verdict(results) == verdict  # type: ignore[arg-type]
