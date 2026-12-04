"""Conformance fixture files (``lasm-conformance-fixtures`` version 1): validation and a pure driver.

A fixture names abstract calls and outcome classes, never a route, status code or table, so the
same file runs against an in-process subject, a frozen reference service and a hosted actor. A
runner owns the I/O: it maps each call to its subject's transport and each response to an
``Observation``. This module only hands out calls, matches observations and judges cases.

Step cases are driven by ``drive_case``, a generator: it yields each ``FixtureCall``, takes the
subject's ``Observation`` through ``send``, and returns a ``CaseResult``. Schedule cases are
planned by ``schedule_plan`` from a seed given as input, run concurrently by the runner, and
judged by ``judge_schedule`` against the case's invariants. Nothing here consults a clock or a
random source.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Generator, Iterable, Mapping, Sequence
from typing import Literal, NotRequired, TypeAlias, TypedDict, cast

from ._json_schema import child, finding, json_equal, shape_findings
from ._schema_fixtures import (
    FIXTURE_DEFINITIONS,
    FIXTURE_FORMAT,
    FIXTURE_FORMAT_VERSION,
    INVARIANTS,
    OUTCOMES,
    SUITES,
    fixture_schema,
)
from .domain import JsonValue, ValidationFinding, ValidationResult, validation_result

__all__ = [
    "FIXTURE_FORMAT",
    "FIXTURE_FORMAT_VERSION",
    "INVARIANTS",
    "OUTCOMES",
    "SUITES",
    "SUITE_CALLS",
    "CaseResult",
    "FixtureCall",
    "Observation",
    "ScheduleObservations",
    "SchedulePlan",
    "drive_case",
    "fixture_schema",
    "judge_schedule",
    "match_body",
    "run_in_process",
    "schedule_plan",
    "validate_fixture_file",
]

Outcome: TypeAlias = Literal[
    "ok", "conflict", "invalid", "unauthorized", "idempotency-mismatch", "fail-closed", "unavailable", "unsupported"
]
# not-applicable: a reviewed case deviation says the case does not apply to this subject, so it was not run.
CaseVerdict: TypeAlias = Literal["pass", "fail", "cannot-tell", "not-applicable"]

SUITE_CALLS: Mapping[str, tuple[str, ...]] = {
    "governance-decision": ("accept-policy", "decide"),
    # Governance's own writes to the ledger: what it records for each acceptance, decision and
    # lifecycle change. put-application is paseo-core's management channel (D-014).
    "governance-ledger": ("accept-policy", "decide", "put-application", "read-stream"),
    "ledger-storage": ("append", "read-stream", "read-global", "mutate"),
    # An exported episode (patchrig.episode-export/1): read it, re-derive governance's answers from
    # its own editions and request, and read the ledger events it says were recorded, by stream
    # version or, for a decision, by its D-016 event id.
    "episode": ("read-export", "redecide", "read-event", "read-decision"),
}
ANY_KINDS = ("any", "null", "string", "integer", "number", "boolean", "object", "array", "timestamp")
_MATCHER_KEYS = ("$any", "$bind", "$ref", "$absent", "$partial")
_TIMESTAMP = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:\d{2})$")
_MISSING = object()


class FixtureCall(TypedDict):
    """One call to make. Exactly one of ``input`` and ``rawBody`` is present."""

    step: int
    call: str
    input: NotRequired[JsonValue]
    rawBody: NotRequired[str]
    credential: NotRequired[str]


class Observation(TypedDict):
    """What a subject answered, as its adapter classified it."""

    outcome: Outcome
    body: NotRequired[JsonValue]


class Difference(TypedDict):
    path: str
    message: str


class CaseResult(TypedDict):
    caseId: str
    subject: str
    result: CaseVerdict
    stepsObserved: int
    subsetSteps: list[int]
    deviationsApplied: list[str]
    failedStep: NotRequired[int]
    difference: NotRequired[Difference]
    seed: NotRequired[int]
    invariantFailures: NotRequired[list[Difference]]


# --- validation -----------------------------------------------------------------------------


def _matcher(value: object) -> tuple[str, object] | None:
    if isinstance(value, Mapping) and len(value) == 1:
        ((key, argument),) = value.items()
        if isinstance(key, str) and key.startswith("$"):
            return key, argument
    return None


def _matcher_findings(value: object, path: str, bound: set[str], binding: bool, findings: list[ValidationFinding]) -> None:
    """Check matcher syntax under ``value``; record ``$bind`` names in ``bound`` when ``binding``."""
    matched = _matcher(value)
    if matched is not None:
        key, argument = matched
        if key not in _MATCHER_KEYS:
            findings.append(finding("fixture.unknown_matcher", path, f"Unknown matcher {key}; expected one of: {', '.join(_MATCHER_KEYS)}."))
        elif key == "$any" and not (argument in ANY_KINDS or (isinstance(argument, list) and argument and all(kind in ANY_KINDS for kind in argument))):
            findings.append(finding("fixture.invalid_matcher", path, f"$any takes one of, or a list of: {', '.join(ANY_KINDS)}."))
        elif key == "$absent" and argument is not True:
            findings.append(finding("fixture.invalid_matcher", path, "$absent takes true."))
        elif key in ("$bind", "$ref") and (not isinstance(argument, str) or not argument):
            findings.append(finding("fixture.invalid_matcher", path, f"{key} takes a non-empty name."))
        elif key == "$ref" and argument not in bound:
            findings.append(finding("fixture.unbound_reference", path, f"$ref {argument!r} is not bound by an earlier step."))
        elif key == "$bind" and not binding:
            findings.append(finding("fixture.invalid_matcher", path, "$bind may appear only in an expected body."))
        elif key == "$bind":
            bound.add(cast(str, argument))
        elif key == "$partial":
            if isinstance(argument, Mapping):
                _matcher_findings(argument, path, bound, binding, findings)
            else:
                findings.append(finding("fixture.invalid_matcher", path, "$partial takes an object."))
        return
    if isinstance(value, Mapping):
        for key, item in value.items():
            _matcher_findings(item, child(path, str(key)), bound, binding, findings)
    elif isinstance(value, list):
        for index, item in enumerate(value):
            _matcher_findings(item, child(path, index), bound, binding, findings)


def _step_findings(suite: str, steps: Sequence[Mapping[str, object]], path: str, findings: list[ValidationFinding]) -> None:
    calls = SUITE_CALLS[suite]
    bound: set[str] = set()
    for index, step in enumerate(steps):
        step_path = child(path, index)
        if step["call"] not in calls:
            allowed = ", ".join(calls) if calls else "none defined yet"
            findings.append(finding("fixture.unknown_call", f"{step_path}.call", f"Unknown {suite} call {step['call']!r}; expected one of: {allowed}."))
        if ("input" in step) == ("rawBody" in step):
            findings.append(finding("fixture.input_or_raw_body", step_path, "A step sends either input or rawBody."))
        if "input" in step:
            _matcher_findings(step["input"], f"{step_path}.input", bound, False, findings)
        if "credential" in step and not cast(str, step["credential"]).strip():
            findings.append(finding("fixture.required", f"{step_path}.credential", "A credential names a principal, or is none or wrong."))
        expect = cast(Mapping[str, object], step["expect"])
        if "sameAs" in expect:
            same_as = cast(int, expect["sameAs"])
            if same_as >= index:
                findings.append(finding("fixture.invalid_same_as", f"{step_path}.expect.sameAs", "sameAs must name an earlier step."))
            if "body" in expect or "bodyMatch" in expect:
                findings.append(finding("fixture.invalid_same_as", f"{step_path}.expect", "sameAs replaces body and bodyMatch."))
        if "body" in expect:
            _matcher_findings(expect["body"], f"{step_path}.expect.body", bound, True, findings)


def _schedule_findings(suite: str, schedule: Mapping[str, object], path: str, findings: list[ValidationFinding]) -> None:
    if suite != "ledger-storage":
        findings.append(finding("fixture.schedule_not_supported", path, "Only ledger-storage cases may use a schedule."))
    writers = cast(Sequence[Mapping[str, object]], schedule["writers"])
    if not writers:
        findings.append(finding("fixture.required", f"{path}.writers", "A schedule needs at least one writer."))
    if not cast(Sequence[int], schedule["seeds"]):
        findings.append(finding("fixture.required", f"{path}.seeds", "A schedule needs at least one seed."))
    streams = [writer["stream"] for writer in writers]
    for index, stream in enumerate(streams):
        if stream in streams[:index]:
            findings.append(finding("fixture.duplicate_stream", child(f"{path}.writers", index), f"Each writer owns its stream; {stream!r} is repeated."))


def validate_fixture_file(value: object) -> ValidationResult:
    """Check a fixture file's shape, then its suite vocabulary, step references and matchers."""
    findings = shape_findings({"$ref": "#/$defs/FixtureFile"}, value, "fixture", FIXTURE_DEFINITIONS)
    if findings:
        return validation_result(findings)
    document = cast(Mapping[str, object], value)
    suite = cast(str, document["suite"])
    cases = cast(Sequence[Mapping[str, object]], document["cases"])
    seen: set[str] = set()
    for index, case in enumerate(cases):
        path = child("fixture.cases", index)
        case_id = cast(str, case["id"])
        if case_id in seen:
            findings.append(finding("fixture.duplicate_case", f"{path}.id", f"Case id {case_id!r} is repeated."))
        seen.add(case_id)
        if ("steps" in case) == ("schedule" in case):
            findings.append(finding("fixture.steps_or_schedule", path, "A case has either steps or a schedule."))
        if "steps" in case:
            _step_findings(suite, cast(Sequence[Mapping[str, object]], case["steps"]), f"{path}.steps", findings)
        if "schedule" in case:
            _schedule_findings(suite, cast(Mapping[str, object], case["schedule"]), f"{path}.schedule", findings)
    for index, deviation in enumerate(cast(Sequence[Mapping[str, object]], document.get("deviations", []))):
        path = child("fixture.deviations", index)
        if deviation["case"] not in seen:
            findings.append(finding("fixture.unknown_case", f"{path}.case", f"No case {deviation['case']!r} in this file."))
        if deviation.get("scope", "value") == "case":
            if "path" in deviation or "observed" in deviation or "step" in deviation:
                findings.append(finding("fixture.invalid_deviation", path, "A case deviation has no step, path or observed value."))
        elif "path" not in deviation or "observed" not in deviation:
            findings.append(finding("fixture.invalid_deviation", path, "A value deviation needs a path and an observed value; use scope case for a case that does not apply."))
        elif not _is_pointer(cast(str, deviation["path"])):
            findings.append(finding("fixture.invalid_pointer", f"{path}.path", "path is a JSON Pointer into the expected body, such as /basis."))
    return validation_result(findings)


# --- matching -------------------------------------------------------------------------------


def _same(left: object, right: object) -> bool:
    if isinstance(left, Mapping) and isinstance(right, Mapping):
        return left.keys() == right.keys() and all(_same(left[key], right[key]) for key in left)
    if isinstance(left, list) and isinstance(right, list):
        return len(left) == len(right) and all(_same(a, b) for a, b in zip(left, right))
    if isinstance(left, (Mapping, list)) or isinstance(right, (Mapping, list)):
        return False
    return json_equal(left, right)


def _kind_matches(kind: object, value: object) -> bool:
    if isinstance(kind, list):
        return any(_kind_matches(option, value) for option in kind)
    if kind == "null":
        return value is None
    if kind == "any":
        return True
    if kind == "string":
        return isinstance(value, str)
    if kind == "timestamp":
        return isinstance(value, str) and bool(_TIMESTAMP.match(value))
    if kind == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if kind == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if kind == "boolean":
        return isinstance(value, bool)
    if kind == "object":
        return isinstance(value, Mapping)
    return kind == "array" and isinstance(value, list)


def match_body(expected: object, actual: object, path: str, bindings: dict[str, JsonValue], subset: bool = False) -> Difference | None:
    """The first difference between an expected body (with matchers) and an observed one.

    ``$bind`` records into ``bindings``. With ``subset``, observed objects may carry keys the
    expectation does not name; arrays always match element by element.
    """
    if actual is _MISSING:
        return {"path": path, "message": "Expected a value, but none was returned."}
    matched = _matcher(expected)
    if matched is not None:
        key, argument = matched
        if key == "$any":
            kinds = " or ".join(cast(list[str], argument)) if isinstance(argument, list) else argument
            return None if _kind_matches(argument, actual) else {"path": path, "message": f"Expected any {kinds}."}
        if key == "$absent":
            return {"path": path, "message": "Expected no value."}
        if key == "$partial":
            if not isinstance(actual, Mapping):
                return {"path": path, "message": "Expected an object."}
            # Unnamed keys are ignored at this level only; nested values match as the step does.
            return _match_object(cast(Mapping[str, object], argument), actual, path, bindings, subset, ignore_extra=True)
        name = cast(str, argument)
        if key == "$bind" and name not in bindings:
            bindings[name] = cast(JsonValue, actual)
            return None
        return None if _same(bindings.get(name), actual) else {"path": path, "message": f"Expected the value bound as {name!r}."}
    if isinstance(expected, Mapping):
        if not isinstance(actual, Mapping):
            return {"path": path, "message": "Expected an object."}
        return _match_object(expected, actual, path, bindings, subset, ignore_extra=subset)
    if isinstance(expected, list):
        if not isinstance(actual, list) or len(actual) != len(expected):
            return {"path": path, "message": f"Expected an array of {len(expected)} items."}
        for index, (item, observed) in enumerate(zip(expected, actual)):
            difference = match_body(item, observed, child(path, index), bindings, subset)
            if difference is not None:
                return difference
        return None
    return None if _same(expected, actual) else {"path": path, "message": f"Expected {expected!r} but found {actual!r}."}


def _match_object(
    expected: Mapping[str, object], actual: Mapping[str, object], path: str, bindings: dict[str, JsonValue], subset: bool, ignore_extra: bool
) -> Difference | None:
    for key, item in expected.items():
        item_path = child(path, key)
        if _matcher(item) == ("$absent", True):
            if key in actual:
                return {"path": item_path, "message": "Expected no value."}
            continue
        difference = match_body(item, actual.get(key, _MISSING), item_path, bindings, subset)
        if difference is not None:
            return difference
    if not ignore_extra:
        for key in actual:
            if key not in expected:
                return {"path": child(path, key), "message": "Unexpected property."}
    return None


def _substitute(value: JsonValue, bindings: Mapping[str, JsonValue]) -> JsonValue:
    matched = _matcher(value)
    if matched is not None and matched[0] == "$ref":
        return bindings[cast(str, matched[1])]
    if isinstance(value, Mapping):
        return {key: _substitute(item, bindings) for key, item in value.items()}
    if isinstance(value, list):
        return [_substitute(item, bindings) for item in value]
    return value


# --- deviations -----------------------------------------------------------------------------


def _is_pointer(pointer: str) -> bool:
    return pointer == "" or (pointer.startswith("/") and re.fullmatch(r"(/([^~/]|~[01])*)*", pointer) is not None)


def _pointer_parts(pointer: str) -> list[str]:
    return [part.replace("~1", "/").replace("~0", "~") for part in pointer.split("/")[1:]]


def _replace_at(document: JsonValue, parts: Sequence[str], replacement: JsonValue) -> JsonValue:
    if not parts:
        return replacement
    head, rest = parts[0], parts[1:]
    if isinstance(document, list) and head.isdigit() and int(head) < len(document):
        copy = list(document)
        copy[int(head)] = _replace_at(copy[int(head)], rest, replacement)
        return copy
    if isinstance(document, Mapping):
        updated = dict(document)
        updated[head] = _replace_at(updated.get(head, {}), rest, replacement)
        return updated
    return document


def _apply_deviations(expected: JsonValue, case_id: str, step: int, subject: str, deviations: Iterable[Mapping[str, object]], applied: list[str]) -> JsonValue:
    for deviation in deviations:
        if deviation.get("scope", "value") != "value":
            continue
        if deviation["subject"] != subject or deviation["case"] != case_id or deviation.get("step", step) != step:
            continue
        pointer = cast(str, deviation["path"])
        expected = _replace_at(expected, _pointer_parts(pointer), cast(JsonValue, deviation["observed"]))
        applied.append(f"steps[{step}].body{pointer}")
    return expected


# --- step driver ----------------------------------------------------------------------------


def _result(case_id: str, subject: str, verdict: CaseVerdict, observed: int, subset: list[int], applied: list[str]) -> CaseResult:
    return {"caseId": case_id, "subject": subject, "result": verdict, "stepsObserved": observed, "subsetSteps": subset, "deviationsApplied": applied}


def drive_case(
    case: Mapping[str, object],
    subject: str,
    deviations: Iterable[Mapping[str, object]] = (),
) -> Generator[FixtureCall, Observation, CaseResult]:
    """Drive one validated step case. Yields each call; send back the subject's observation.

    Stops at the first failing step, because later steps may depend on it. An ``unavailable``
    observation the step did not expect makes the case cannot-tell rather than fail.
    """
    case_id = cast(str, case["id"])
    deviations = list(deviations)
    for deviation in deviations:
        if deviation.get("scope") == "case" and deviation["subject"] == subject and deviation["case"] == case_id:
            result = _result(case_id, subject, "not-applicable", 0, [], [f"case: {deviation['reason']}"])
            return result
    bindings: dict[str, JsonValue] = {}
    bodies: list[object] = []
    subset_steps: list[int] = []
    applied: list[str] = []
    for index, step in enumerate(cast(Sequence[Mapping[str, object]], case.get("steps", []))):
        expect = cast(Mapping[str, object], step["expect"])
        call: FixtureCall = {"step": index, "call": cast(str, step["call"])}
        if "input" in step:
            call["input"] = _substitute(cast(JsonValue, step["input"]), bindings)
        else:
            call["rawBody"] = cast(str, step["rawBody"])
        if "credential" in step:
            call["credential"] = cast(str, step["credential"])
        observation = yield call
        body = observation.get("body", _MISSING)
        bodies.append(body)
        observed = index + 1

        def failed(difference: Difference) -> CaseResult:
            result = _result(case_id, subject, "fail", observed, subset_steps, applied)
            result["failedStep"] = index
            result["difference"] = difference
            return result

        if observation["outcome"] == "unavailable" and expect["outcome"] != "unavailable":
            result = _result(case_id, subject, "cannot-tell", observed, subset_steps, applied)
            result["failedStep"] = index
            result["difference"] = {"path": "outcome", "message": "The subject was unavailable."}
            return result
        if observation["outcome"] != expect["outcome"]:
            return failed({"path": "outcome", "message": f"Expected {expect['outcome']} but observed {observation['outcome']}."})
        if "sameAs" in expect:
            earlier = bodies[cast(int, expect["sameAs"])]
            if earlier is _MISSING or body is _MISSING:
                if earlier is not body:
                    return failed({"path": "body", "message": f"Expected the same answer as step {expect['sameAs']}."})
                continue
            difference = match_body(earlier, body, "body", {}, False)
            if difference is not None:
                difference["message"] = f"Differs from step {expect['sameAs']}: {difference['message']}"
                return failed(difference)
        elif "body" in expect:
            expected = _apply_deviations(cast(JsonValue, expect["body"]), case_id, index, subject, deviations, applied)
            subset = expect.get("bodyMatch") == "subset"
            if subset:
                subset_steps.append(index)
            difference = match_body(expected, body, "body", bindings, subset)
            if difference is not None:
                return failed(difference)
    return _result(case_id, subject, "pass", len(bodies), subset_steps, applied)


def run_in_process(
    document: Mapping[str, object],
    subject: str,
    make_subject: Callable[[Mapping[str, object]], Callable[[FixtureCall], Observation] | None],
) -> list[CaseResult]:
    """Run every step case in a validated fixture file against a subject that answers synchronously.

    ``make_subject`` receives each case and returns a fresh subject seeded from its ``given``,
    so cases never share state, or ``None`` when it cannot provide that state (a hosted subject
    that can't be made not-ready, or seeding that failed). Such a case is cannot-tell, never a
    pass. Schedule cases need concurrency and are left to a runner.
    """
    deviations = cast(Sequence[Mapping[str, object]], document.get("deviations", []))
    results: list[CaseResult] = []
    for case in cast(Sequence[Mapping[str, object]], document["cases"]):
        if "steps" not in case:
            continue
        driver = drive_case(case, subject, deviations)
        answer: Callable[[FixtureCall], Observation] | None = None
        try:
            call = next(driver)
            answer = make_subject(case)
            if answer is None:
                driver.close()
                result = _result(cast(str, case["id"]), subject, "cannot-tell", 0, [], [])
                result["difference"] = {"path": "given", "message": "The subject could not be put in the case's given state."}
                results.append(result)
                continue
            while True:
                call = driver.send(answer(call))
        except StopIteration as stop:
            results.append(stop.value)
    return results


# --- schedules ------------------------------------------------------------------------------


class PlannedCall(TypedDict):
    call: Literal["append"]
    input: JsonValue
    delayMs: int
    retryOf: NotRequired[int]


class PlannedLane(TypedDict):
    lane: str
    principal: NotRequired[str]
    calls: list[PlannedCall]


class SchedulePlan(TypedDict):
    caseId: str
    seed: int
    lanes: list[PlannedLane]
    pollLimit: int


class AppendAck(TypedDict):
    """An append acknowledgement, normalized by the adapter."""

    lane: str
    call: int
    outcome: Outcome
    firstVersion: NotRequired[int]
    lastVersion: NotRequired[int]


class GlobalEvent(TypedDict):
    globalPosition: int
    streamId: str
    streamVersion: int


class ScheduleObservations(TypedDict):
    appends: list[AppendAck]
    # The global position the reader had already seen when the writers started (0 on an empty ledger).
    readerStart: int
    # Each poll is what one global read returned, in the order the reader made them; the last
    # polls drain the index after the writers finish.
    polls: list[list[GlobalEvent]]
    # Each stream's versions as a final stream read returned them.
    streams: dict[str, list[int]]


def _lcg(state: int) -> int:
    # Numerical Recipes constants; deterministic across Python builds and platforms.
    return (1664525 * state + 1013904223) % 2**32


def _seeded_stream(stream: str, seed: int) -> str:
    # Each seed writes its own streams, so several seeds can run against one ledger instance.
    return f"{stream}.seed-{seed}"


def schedule_plan(case: Mapping[str, object], seed: int) -> SchedulePlan:
    """The calls each writer lane makes for one seed: batches, delays, and simulated lost acknowledgements.

    Each writer owns its stream, suffixed ``.seed-<seed>`` so seeds don't collide, and its
    expected versions are known in advance. A batch the
    schedule retries is sent again unchanged, as a writer would after a lost acknowledgement.
    """
    case_id = cast(str, case["id"])
    schedule = cast(Mapping[str, object], case["schedule"])
    max_delay = cast(int, schedule.get("maxDelayMs", 25))
    state = seed % 2**32
    lanes: list[PlannedLane] = []
    for writer_index, writer in enumerate(cast(Sequence[Mapping[str, object]], schedule["writers"])):
        size = cast(int, writer.get("batchSize", 1))
        retry_every = cast(int, writer.get("retryEvery", 0))
        calls: list[PlannedCall] = []
        for batch in range(cast(int, writer["batches"])):
            events: list[JsonValue] = [
                {
                    "event_id": f"probe/{case_id}/{seed}/{writer_index}/{batch}/{item}",
                    "type": cast(str, writer["eventType"]),
                    "schema_version": 1,
                    # Fixture inputs follow the subject's wire format; rastro carries data inline or by reference.
                    "data": {"inline": {"case": case_id, "seed": seed, "writer": writer_index, "batch": batch, "item": item}},
                }
                for item in range(size)
            ]
            append: JsonValue = {"stream_id": _seeded_stream(cast(str, writer["stream"]), seed), "expected_version": batch * size, "events": events}
            state = _lcg(state)
            calls.append({"call": "append", "input": append, "delayMs": state % (max_delay + 1)})
            if retry_every and (batch + 1) % retry_every == 0:
                state = _lcg(state)
                calls.append({"call": "append", "input": append, "delayMs": state % (max_delay + 1), "retryOf": len(calls) - 1})
        lane: PlannedLane = {"lane": f"writer-{writer_index}", "calls": calls}
        if "principal" in writer:
            lane["principal"] = cast(str, writer["principal"])
        lanes.append(lane)
    return {"caseId": case_id, "seed": seed, "lanes": lanes, "pollLimit": cast(int, schedule.get("pollLimit", 100))}


def judge_schedule(case: Mapping[str, object], plan: SchedulePlan, observed: ScheduleObservations, subject: str) -> CaseResult:
    """Judge one seeded run of a schedule case against its invariants."""
    schedule = cast(Mapping[str, object], case["schedule"])
    invariants = cast(Sequence[str], schedule["invariants"])
    failures: list[Difference] = []
    acks = {(ack["lane"], ack["call"]): ack for ack in observed["appends"]}
    if any(ack["outcome"] == "unavailable" for ack in observed["appends"]):
        result = _result(plan["caseId"], subject, "cannot-tell", len(observed["appends"]), [], [])
        result["seed"] = plan["seed"]
        result["difference"] = {"path": "appends", "message": "An append was unavailable."}
        return result
    committed: set[tuple[str, int]] = set()
    expected_counts: dict[str, int] = {}
    for lane in plan["lanes"]:
        for index, call in enumerate(lane["calls"]):
            append = cast(Mapping[str, object], call["input"])
            stream = cast(str, append["stream_id"])
            size = len(cast(list[object], append["events"]))
            ack = acks.get((lane["lane"], index))
            path = f"{lane['lane']}.calls[{index}]"
            if ack is None or ack["outcome"] != "ok":
                failures.append({"path": path, "message": f"Expected ok but observed {ack['outcome'] if ack else 'no acknowledgement'}."})
                continue
            if "retryOf" not in call:
                expected_counts[stream] = expected_counts.get(stream, 0) + size
                first = cast(int, append["expected_version"]) + 1
                committed.update((stream, version) for version in range(first, first + size))
            elif "idempotent-retry" in invariants:
                original = acks.get((lane["lane"], call["retryOf"]))
                if original is None or (original.get("firstVersion"), original.get("lastVersion")) != (ack.get("firstVersion"), ack.get("lastVersion")):
                    failures.append({"path": path, "message": "A retried batch was not answered with the original versions."})
    if "per-stream-gapless" in invariants:
        for stream, count in expected_counts.items():
            if observed["streams"].get(stream) != list(range(1, count + 1)):
                failures.append({"path": f"streams[{stream!r}]", "message": f"Expected versions 1 to {count} with no gaps or duplicates."})
    seen = [event for poll in observed["polls"] for event in poll]
    if "no-global-skip" in invariants:
        previous = observed["readerStart"]
        for event in seen:
            if event["globalPosition"] != previous + 1:
                failures.append({
                    "path": "polls",
                    "message": f"After position {previous} the reader saw {event['globalPosition']}; a position was skipped or repeated.",
                })
                break
            previous = event["globalPosition"]
    if "global-complete" in invariants:
        missing = committed - {(event["streamId"], event["streamVersion"]) for event in seen}
        if missing:
            stream, version = min(missing)
            failures.append({"path": "polls", "message": f"{len(missing)} committed events never reached the global log, first {stream}@{version}."})
    result = _result(plan["caseId"], subject, "fail" if failures else "pass", len(observed["appends"]), [], [])
    result["seed"] = plan["seed"]
    if failures:
        result["invariantFailures"] = failures
        result["difference"] = failures[0]
    return result
