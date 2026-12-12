"""Faults planted in the study-room example, each named by the finding code it must produce."""

from __future__ import annotations

import copy
from collections.abc import Callable
from typing import Any

import pytest

from lasm_core import evaluate_conformance, normalize_trace, validate_conformance_case, validate_trace
from lasm_examples import study_room_conformance_case


def _case() -> Any:
    return copy.deepcopy(study_room_conformance_case)


def _evaluation_codes(case: Any) -> set[str]:
    return {finding["code"] for result in evaluate_conformance(case)["dimensions"] for finding in result["findings"]}


def _validation_codes(case: Any) -> set[str]:
    return {finding["code"] for finding in validate_conformance_case(case)["findings"]}


def _without(*event_types: str) -> Callable[[Any], None]:
    def plant(case: Any) -> None:
        case["trace"] = [event for event in case["trace"] if event["type"] not in event_types]

    return plant


def _with_event(event_type: str, subject_id: str) -> Callable[[Any], None]:
    def plant(case: Any) -> None:
        case["trace"] = [*case["trace"], {"type": event_type, "sequence": 100, "actorId": "harness", "subjectId": subject_id, "evidence": {"reason": "planted"}}]

    return plant


def _disputed_source(case: Any) -> None:
    case["assembly"]["provenance"][0]["status"] = "disputed"


def _invalid_assembly(case: Any) -> None:
    case["assembly"]["concepts"][0]["sourceIds"] = ["source.missing"]


def _policy_after_the_governed_call(case: Any) -> None:
    for event in case["trace"]:
        if event["type"] in ("policy.check_passed", "lasm.evaluation_passed"):
            event["sequence"] += 7


@pytest.mark.parametrize(
    ("plant", "code"),
    [
        (_invalid_assembly, "reality.invalid_assembly"),
        (_disputed_source, "reality.disputed_source"),
        (_without("state.transition_committed"), "state.required_transition_missing"),
        (_without("outcome.validated"), "outcome.required_not_validated"),
        (_without("task.completed"), "evidence.required_event_missing"),
        (_without("evidence.linked"), "evidence.links_missing"),
        (_with_event("policy.check_failed", "policy.booking-eligibility"), "governance.policy_failed"),
        (_with_event("harness.permission_denied", "bookings:create"), "governance.permission_denied"),
        (_policy_after_the_governed_call, "governance.policy_too_late"),
    ],
    ids=lambda value: value if isinstance(value, str) else None,
)
def test_planted_fault_is_found_by_the_evaluator(plant: Callable[[Any], None], code: str) -> None:
    case = _case()
    plant(case)
    assert code in _evaluation_codes(case)
    assert code not in _evaluation_codes(study_room_conformance_case)


def test_mismatched_assembly_references_are_validation_errors() -> None:
    case = _case()
    case["initialState"]["assemblyId"] = "lasm.other"
    case["initialState"]["assemblyVersion"] = "0"
    case["scenario"]["reality"]["assemblyId"] = "lasm.other"
    case["scenario"]["reality"]["assemblyVersion"] = "0"
    case["scenario"]["reality"]["initialStateId"] = "state.other"
    codes = _validation_codes(case)
    assert {"state.assembly_mismatch", "state.version_mismatch", "scenario.assembly_mismatch", "scenario.version_mismatch", "scenario.state_mismatch"} <= codes


def test_a_transition_without_an_event_is_still_valid() -> None:
    case = _case()
    del case["transitions"][0]["eventId"]
    assert validate_conformance_case(case)["valid"]


def test_trace_events_without_an_actor_or_sequence_and_with_a_timestamp() -> None:
    trace: Any = [
        {"type": "intent.submitted", "sequence": 1, "subjectId": "scenario"},
        {"type": "intent.submitted", "actorId": "member", "subjectId": "scenario", "timestamp": "2026-12-11T10:00:00Z"},
    ]
    normalized = normalize_trace(trace)
    assert [finding["code"] for finding in normalized["findings"]] == ["trace.missing_actor"]
    assert [event.get("timestamp") for event in normalized["events"]] == ["2026-12-11T10:00:00Z"]
    assert "fixture.duplicate_id" not in {finding["code"] for finding in validate_trace(trace)["findings"]}
