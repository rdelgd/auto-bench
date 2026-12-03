"""Conformance fixture format version 1: schema, validation, matching, the step driver, and schedules."""

from __future__ import annotations

import copy
import json
from collections.abc import Callable, Generator, Mapping
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator

import lasm_core
from lasm_core import conformance_fixtures as cf
from lasm_core._schema_fixtures import schema_files

SCHEMA_DIR = Path(lasm_core.__file__).parent / "schemas" / "fixtures"
DRAFT = json.loads((Path(__file__).parent / "conformance" / "governance-decision-draft.json").read_text(encoding="utf-8"))


def _codes(value: object) -> list[str]:
    return [item["code"] for item in cf.validate_fixture_file(value)["findings"]]


def _file(suite: str, *cases: dict[str, Any], **extra: Any) -> dict[str, Any]:
    return {"format": cf.FIXTURE_FORMAT, "formatVersion": 1, "suite": suite, "source": {"project": "auto-bench"}, "cases": list(cases), **extra}


def _step(call: str, expect: dict[str, Any], **input: Any) -> dict[str, Any]:
    return {"call": call, "input": input, "expect": expect}


def _run(case: Mapping[str, object], answer: Callable[[cf.FixtureCall], cf.Observation], subject: str = "fake", deviations: Any = ()) -> tuple[cf.CaseResult, list[cf.FixtureCall]]:
    calls: list[cf.FixtureCall] = []
    driver: Generator[cf.FixtureCall, cf.Observation, cf.CaseResult] = cf.drive_case(case, subject, deviations)
    try:
        call = next(driver)
        while True:
            calls.append(call)
            call = driver.send(answer(call))
    except StopIteration as stop:
        return stop.value, calls


# --- schema ---------------------------------------------------------------------------------


def test_checked_in_schema_is_current_and_valid() -> None:
    checked_in = {path.name: json.loads(path.read_text(encoding="utf-8")) for path in SCHEMA_DIR.glob("*.json")}
    assert checked_in == json.loads(json.dumps(schema_files()))
    for schema in checked_in.values():
        Draft202012Validator.check_schema(schema)


def test_the_draft_from_logical_assembly_is_accepted_by_both_validators() -> None:
    (schema,) = schema_files().values()
    assert list(Draft202012Validator(schema).iter_errors(DRAFT)) == []
    assert cf.validate_fixture_file(DRAFT) == {"valid": True, "findings": []}


@pytest.mark.parametrize(
    ("mutate", "code"),
    [
        (lambda f: f.update(formatVersion=2), "format.invalid_value"),
        (lambda f: f.update(suite="benchmark"), "format.invalid_value"),
        (lambda f: f["cases"][0]["steps"][0]["expect"].update(outcome="teapot"), "format.invalid_value"),
        (lambda f: f["cases"][0]["given"]["applications"][0].update(state="registered"), "format.invalid_value"),
        (lambda f: f["cases"][0].update(owner="nuveris"), "format.unknown_property"),
    ],
)
def test_shape_errors_agree_with_jsonschema(mutate: Callable[[dict[str, Any]], None], code: str) -> None:
    broken = copy.deepcopy(DRAFT)
    mutate(broken)
    (schema,) = schema_files().values()
    assert list(Draft202012Validator(schema).iter_errors(broken))
    assert code in _codes(broken)


# --- semantic validation --------------------------------------------------------------------


def test_semantic_errors_are_reported() -> None:
    ok = {"outcome": "ok"}
    bad = _file(
        "governance-decision",
        {"id": "a", "description": "", "steps": [_step("append", ok), _step("decide", {"outcome": "ok", "sameAs": 1})]},
        {"id": "a", "description": "", "steps": [_step("decide", ok, id={"$ref": "never-bound"})]},
        {"id": "b", "description": "", "steps": [], "schedule": {"writers": [], "seeds": [], "invariants": []}},
        {"id": "c", "description": "", "steps": [_step("decide", {"outcome": "ok", "body": {"x": {"$any": "date"}, "y": {"$when": 1}, "z": {"$any": ["integer", "null"]}, "w": {"$any": []}}})]},
        deviations=[{"subject": "django", "case": "zz", "path": "basis", "observed": "rule:x", "reason": ""}],
    )
    assert _codes(bad) == [
        "fixture.unknown_call",
        "fixture.invalid_same_as",
        "fixture.duplicate_case",
        "fixture.unbound_reference",
        "fixture.steps_or_schedule",
        "fixture.schedule_not_supported",
        "fixture.required",
        "fixture.required",
        "fixture.invalid_matcher",
        "fixture.unknown_matcher",
        "fixture.invalid_matcher",
        "fixture.unknown_case",
        "fixture.invalid_pointer",
    ]


def test_a_reference_must_be_bound_by_an_earlier_expected_body() -> None:
    bind = _step("decide", {"outcome": "ok", "body": {"decision_id": {"$bind": "d"}}})
    use = _step("decide", {"outcome": "ok"}, decision_id={"$ref": "d"})
    assert _codes(_file("governance-decision", {"id": "a", "description": "", "steps": [bind, use]})) == []
    assert _codes(_file("governance-decision", {"id": "a", "description": "", "steps": [use, bind]})) == ["fixture.unbound_reference"]
    assert _codes(_file("governance-decision", {"id": "a", "description": "", "steps": [_step("decide", {"outcome": "ok"}, x={"$bind": "d"})]})) == [
        "fixture.invalid_matcher"
    ]


# --- matching -------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("expected", "actual", "subset", "difference_path"),
    [
        ({"a": 1, "b": [True, None]}, {"a": 1, "b": [True, None]}, False, None),
        ({"a": 1}, {"a": 1.0}, False, None),
        ({"a": 1}, {"a": True}, False, "body.a"),
        ({"a": 1}, {"a": 1, "b": 2}, False, "body.b"),
        ({"a": 1}, {"a": 1, "b": 2}, True, None),
        ({"a": [1]}, {"a": [1, 2]}, True, "body.a"),
        ({"a": {"$any": "timestamp"}}, {"a": "2026-12-03T10:00:00Z"}, False, None),
        ({"a": {"$any": "timestamp"}}, {"a": "yesterday"}, False, "body.a"),
        ({"a": {"$any": "integer"}}, {"a": 3}, False, None),
        ({"a": {"$any": "integer"}}, {"a": False}, False, "body.a"),
        ({"p": {"$any": ["integer", "null"]}}, {"p": None}, False, None),
        ({"p": {"$any": ["integer", "null"]}}, {"p": 12}, False, None),
        ({"p": {"$any": ["integer", "null"]}}, {"p": "12"}, False, "body.p"),
        ({"a": {"$absent": True}}, {}, False, None),
        ({"a": {"$absent": True}}, {"a": None}, False, "body.a"),
        ({"a": 1}, {}, False, "body.a"),
        ({"policy": {"streamId": "policy:p"}}, {"policy": "policy:p"}, False, "body.policy"),
    ],
)
def test_match_body(expected: Any, actual: Any, subset: bool, difference_path: str | None) -> None:
    difference = cf.match_body(expected, actual, "body", {}, subset)
    assert (difference and difference["path"]) == difference_path


def test_bind_then_compare() -> None:
    bindings: dict[str, Any] = {}
    assert cf.match_body({"id": {"$bind": "x"}}, {"id": "d-1"}, "body", bindings) is None
    assert bindings == {"x": "d-1"}
    assert cf.match_body({"id": {"$bind": "x"}}, {"id": "d-1"}, "body", bindings) is None
    assert cf.match_body({"id": {"$ref": "x"}}, {"id": "d-2"}, "body", bindings) is not None


# --- step driver ----------------------------------------------------------------------------


def _django(call: cf.FixtureCall) -> cf.Observation:
    """Answers like the frozen Django endpoint for the draft's rules."""
    action = call["input"]["action"]  # type: ignore[index, call-overload]
    if action == "application.teardown":
        return {"outcome": "ok", "body": {"decision": "deny", "reason": "Contact roberto@lassembly.com to tear down an application."}}
    return {"outcome": "ok", "body": {"decision": "allow"}}


def test_the_draft_passes_against_django_answers() -> None:
    result, calls = _run(DRAFT["cases"][0], _django, "django")
    assert result == {"caseId": "each-action-is-decided-by-the-policy", "subject": "django", "result": "pass", "stepsObserved": 4, "subsetSteps": [], "deviationsApplied": []}
    assert [call["step"] for call in calls] == [0, 1, 2, 3]
    assert calls[0]["input"] == DRAFT["cases"][0]["steps"][0]["input"]


def test_an_actor_that_adds_citations_fails_exact_and_passes_subset() -> None:
    def actor(call: cf.FixtureCall) -> cf.Observation:
        observation = _django(call)
        observation["body"] = {**observation["body"], "basis": "rule"}  # type: ignore[dict-item]
        return observation

    result, _ = _run(DRAFT["cases"][0], actor, "actor")
    assert (result["result"], result.get("failedStep"), result.get("difference")) == ("fail", 0, {"path": "body.basis", "message": "Unexpected property."})

    subset = copy.deepcopy(DRAFT["cases"][0])
    for step in subset["steps"][:3]:
        step["expect"]["bodyMatch"] = "subset"
    result, _ = _run(subset, actor, "actor")
    assert (result["result"], result["subsetSteps"]) == ("pass", [0, 1, 2])


def test_a_reviewed_deviation_applies_to_its_subject_only() -> None:
    case = copy.deepcopy(DRAFT["cases"][0])
    case["steps"][0]["expect"]["body"] = {"decision": "allow", "basis": "rule"}
    deviation = {"subject": "django", "case": case["id"], "step": 0, "path": "/basis", "observed": {"$absent": True}, "reason": "Django omits the basis."}

    result, _ = _run(case, _django, "django", [deviation])
    assert (result["result"], result["deviationsApplied"]) == ("pass", ["steps[0].body/basis"])
    result, _ = _run(case, _django, "actor", [deviation])
    assert (result["result"], result.get("difference")) == ("fail", {"path": "body.basis", "message": "Expected a value, but none was returned."})


def test_outcome_mismatch_fails_and_unavailable_is_cannot_tell() -> None:
    result, calls = _run(DRAFT["cases"][0], lambda call: {"outcome": "fail-closed"})
    assert (result["result"], result.get("failedStep"), len(calls)) == ("fail", 0, 1)
    result, _ = _run(DRAFT["cases"][0], lambda call: {"outcome": "unavailable"})
    assert (result["result"], result.get("failedStep")) == ("cannot-tell", 0)


def test_a_replay_that_answers_differently_fails() -> None:
    answers = iter(["allow", "allow", "deny", "deny"])

    def flaky(call: cf.FixtureCall) -> cf.Observation:
        return {"outcome": "ok", "body": {"decision": next(answers), **({"reason": "Contact roberto@lassembly.com to tear down an application."} if call["step"] == 2 else {})}}

    result, _ = _run(DRAFT["cases"][0], flaky)
    assert (result["result"], result.get("failedStep")) == ("fail", 3)
    assert result["difference"]["message"].startswith("Differs from step 0")  # type: ignore[index]


def test_bound_values_flow_into_later_inputs() -> None:
    case = {
        "id": "bind",
        "description": "",
        "steps": [
            _step("accept-policy", {"outcome": "ok", "body": {"policy": {"$bind": "cited"}}}),
            _step("decide", {"outcome": "ok"}, cited_policy={"$ref": "cited"}),
        ],
    }
    cited = {"streamId": "policy:p", "streamVersion": 2}
    result, calls = _run(case, lambda call: {"outcome": "ok", "body": {"policy": cited}})
    assert result["result"] == "pass"
    assert calls[1]["input"] == {"cited_policy": cited}


# --- schedules ------------------------------------------------------------------------------

SCHEDULE_CASE: dict[str, Any] = {
    "id": "concurrent-streams",
    "description": "Two writers append to their own streams while a reader polls the global log.",
    "schedule": {
        "writers": [
            {"stream": "test:a", "eventType": "probe.appended", "batches": 3, "batchSize": 2, "retryEvery": 2},
            {"stream": "test:b", "eventType": "probe.appended", "batches": 2},
        ],
        "seeds": [7, 11],
        "invariants": list(cf.INVARIANTS),
        "maxDelayMs": 40,
    },
}


def test_the_schedule_case_is_valid() -> None:
    assert _codes(_file("ledger-storage", SCHEDULE_CASE)) == []
    duplicate = copy.deepcopy(SCHEDULE_CASE)
    duplicate["schedule"]["writers"][1]["stream"] = "test:a"
    assert _codes(_file("ledger-storage", duplicate)) == ["fixture.duplicate_stream"]


def test_plans_are_deterministic_per_seed() -> None:
    first, again, other = cf.schedule_plan(SCHEDULE_CASE, 7), cf.schedule_plan(SCHEDULE_CASE, 7), cf.schedule_plan(SCHEDULE_CASE, 11)
    assert first == again
    assert [c["delayMs"] for lane in first["lanes"] for c in lane["calls"]] != [c["delayMs"] for lane in other["lanes"] for c in lane["calls"]]
    writer_a = first["lanes"][0]["calls"]
    assert [(c["input"]["expected_version"], c.get("retryOf")) for c in writer_a] == [(0, None), (2, None), (2, 1), (4, None)]  # type: ignore[index, call-overload]
    assert all(0 <= c["delayMs"] <= 40 for lane in first["lanes"] for c in lane["calls"])


def _correct_ledger(plan: cf.SchedulePlan, order: list[tuple[int, int]]) -> cf.ScheduleObservations:
    """An in-memory ledger that commits and indexes in arrival order; ``order`` interleaves (lane, call)."""
    streams: dict[str, list[int]] = {}
    answered: dict[tuple[str, int], tuple[int, int]] = {}
    log: list[cf.GlobalEvent] = []
    appends: list[cf.AppendAck] = []
    for lane_index, call_index in order:
        lane = plan["lanes"][lane_index]
        call = lane["calls"][call_index]
        stream = call["input"]["stream_id"]  # type: ignore[index, call-overload]
        size = len(call["input"]["events"])  # type: ignore[index, call-overload]
        key = (stream, call["input"]["expected_version"])  # type: ignore[index, call-overload]
        if key not in answered:
            first = len(streams.get(stream, [])) + 1
            streams.setdefault(stream, []).extend(range(first, first + size))
            log.extend({"globalPosition": len(log) + 1, "streamId": stream, "streamVersion": v} for v in range(first, first + size))
            answered[key] = (first, first + size - 1)
        first, last = answered[key]
        appends.append({"lane": lane["lane"], "call": call_index, "outcome": "ok", "firstVersion": first, "lastVersion": last})
    polls = [log[i : i + 3] for i in range(0, len(log), 3)]
    return {"appends": appends, "readerStart": 0, "polls": polls, "streams": streams}


def _interleave(plan: cf.SchedulePlan) -> list[tuple[int, int]]:
    order = [(lane, index) for lane, entry in enumerate(plan["lanes"]) for index in range(len(entry["calls"]))]
    return sorted(order, key=lambda item: (plan["lanes"][item[0]]["calls"][item[1]]["delayMs"] + 50 * item[1], item[0]))


@pytest.mark.parametrize("seed", SCHEDULE_CASE["schedule"]["seeds"])
def test_a_correct_ledger_passes_every_invariant(seed: int) -> None:
    plan = cf.schedule_plan(SCHEDULE_CASE, seed)
    result = cf.judge_schedule(SCHEDULE_CASE, plan, _correct_ledger(plan, _interleave(plan)), "in-memory")
    assert (result["result"], result["seed"], result.get("invariantFailures")) == ("pass", seed, None)


def test_the_faulty_reference_ledger_is_caught() -> None:
    """Positions handed out from a plain sequence, committed out of order: the reader skips one."""
    plan = cf.schedule_plan(SCHEDULE_CASE, 7)
    observed = _correct_ledger(plan, _interleave(plan))
    log = [event for poll in observed["polls"] for event in poll]
    # Position 2 commits before position 1; the reader, polling from its last seen position, never returns for 1.
    observed["polls"] = [[log[1]], log[2:]]
    result = cf.judge_schedule(SCHEDULE_CASE, plan, observed, "faulty")
    assert result["result"] == "fail"
    assert [failure["path"] for failure in result["invariantFailures"]] == ["polls", "polls"]  # type: ignore[union-attr]
    assert result["invariantFailures"][0]["message"].startswith("After position 0 the reader saw 2")  # type: ignore[index]
    assert "never reached" in result["invariantFailures"][1]["message"]  # type: ignore[index]


def test_a_reader_that_starts_mid_log_is_judged_from_its_start() -> None:
    plan = cf.schedule_plan(SCHEDULE_CASE, 7)
    observed = _correct_ledger(plan, _interleave(plan))
    for poll in observed["polls"]:
        for event in poll:
            event["globalPosition"] += 40
    observed["readerStart"] = 40
    assert cf.judge_schedule(SCHEDULE_CASE, plan, observed, "shared")["result"] == "pass"
    observed["readerStart"] = 39
    assert cf.judge_schedule(SCHEDULE_CASE, plan, observed, "shared")["result"] == "fail"


def test_gaps_and_unfaithful_retries_are_caught() -> None:
    plan = cf.schedule_plan(SCHEDULE_CASE, 7)
    observed = _correct_ledger(plan, _interleave(plan))
    observed["streams"]["test:a.seed-7"] = [1, 2, 4, 5, 6, 7]
    retry = next(ack for ack in observed["appends"] if ack["lane"] == "writer-0" and ack["call"] == 2)
    retry["firstVersion"], retry["lastVersion"] = 5, 6
    result = cf.judge_schedule(SCHEDULE_CASE, plan, observed, "broken")
    messages = sorted(failure["message"] for failure in result["invariantFailures"])  # type: ignore[union-attr]
    assert messages[0].startswith("A retried batch") and messages[1].startswith("Expected versions 1 to 6")


def test_an_unavailable_append_is_cannot_tell() -> None:
    plan = cf.schedule_plan(SCHEDULE_CASE, 7)
    observed = _correct_ledger(plan, _interleave(plan))
    observed["appends"][0]["outcome"] = "unavailable"
    assert cf.judge_schedule(SCHEDULE_CASE, plan, observed, "x")["result"] == "cannot-tell"
