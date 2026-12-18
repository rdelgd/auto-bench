"""Recording a run's observations and turning a run into its two conformance events.

A run is published as a measurement and a separate verdict: ``conformance.observed`` holds what
was sent and observed for every case, and ``conformance.judged`` holds each case's result and
the run's verdict, citing the observation. Both are appended to ``conformance:<run id>`` under
auto-bench's own grant, with ids fixed by the run id, so publishing a run again is a replay.
"""

from __future__ import annotations

import datetime
import hashlib
import json
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any, cast

import lasm_core
from lasm_core import (
    CaseObservation,
    ConformanceJudgedData,
    ConformanceObservedData,
    EnvelopeEpisode,
    EnvelopeFixture,
    EnvelopeSubject,
    FixtureProvenance,
    judge_conformance_run,
    validate_ledger_event_data,
)
from lasm_core.conformance_fixtures import CaseResult, FixtureCall, Observation

RUNNER = {"name": "auto-bench-runner", "version": "0.1.0"}
FIXTURE_FORMAT = "lasm-conformance-fixtures/1"
# Rastro caps a request at 2 MiB; one event stays well inside it, with room for the envelope.
MAX_EVENT_BYTES = 1_000_000

Subject = Callable[[FixtureCall], Observation]


def new_run_id(suite: str, now: datetime.datetime | None = None) -> str:
    stamp = (now or datetime.datetime.now(datetime.timezone.utc)).strftime("%Y%m%dT%H%M%SZ")
    return f"{suite}-{stamp}"


def step_record(call: FixtureCall, observation: Observation) -> dict[str, Any]:
    """One observed step: what was sent (the credential by its fixture name, never a secret) and what came back."""
    record: dict[str, Any] = {"step": call["step"], "call": call["call"]}
    for key in ("input", "rawBody", "credential"):
        if key in call:
            record[key] = call[key]
    record["outcome"] = observation["outcome"]
    if "body" in observation:
        record["body"] = observation["body"]
    return record


def recording(make_subject: Callable[[Mapping[str, object]], Subject | None], sink: list[CaseObservation]) -> Callable[[Mapping[str, object]], Subject | None]:
    """Wrap a subject factory so every step of every case is recorded into ``sink``."""

    def make(case: Mapping[str, object]) -> Subject | None:
        steps: list[dict[str, Any]] = []
        sink.append({"caseId": cast(str, case["id"]), "steps": steps})
        subject = make_subject(case)
        if subject is None:
            return None
        answer: Subject = subject

        def observed(call: FixtureCall) -> Observation:
            observation = answer(call)
            steps.append(step_record(call, observation))
            return observation

        return observed

    return make


def isolate_streams(document: Mapping[str, object], run_id: str, prefix: str = "test:") -> dict[str, Any]:
    """The fixture file with every ``test:`` stream it names suffixed ``.<run id>``.

    Step cases name fixed streams; a run against a shared sandbox ledger must not collide with
    an earlier run. Stream ids are replaced wherever they appear as whole JSON strings, inputs
    and expected bodies alike.
    """
    streams: set[str] = set()
    for case in cast(Sequence[Mapping[str, Any]], document["cases"]):
        for step in case.get("steps", []):
            stream = step.get("input", {}).get("stream_id")
            if isinstance(stream, str) and stream.startswith(prefix):
                streams.add(stream)
        for writer in case.get("schedule", {}).get("writers", []):
            if writer["stream"].startswith(prefix):
                streams.add(writer["stream"])
    text = json.dumps(document)
    for stream in sorted(streams, key=len, reverse=True):
        text = text.replace(json.dumps(stream), json.dumps(f"{stream}.{run_id}"))
    return cast(dict[str, Any], json.loads(text))


def fixture_envelope(path: Path, provenance: FixtureProvenance) -> EnvelopeFixture:
    return {"format": FIXTURE_FORMAT, "digest": "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest(), "provenance": provenance}


def _checked(event_type: str, data: Mapping[str, Any]) -> None:
    findings = validate_ledger_event_data(event_type, 1, data)["findings"]
    if findings:
        raise ValueError(f"{event_type} data is invalid: {findings[0]['path']}: {findings[0]['message']}")
    size = len(json.dumps(data).encode("utf-8"))
    if size > MAX_EVENT_BYTES:
        raise ValueError(f"{event_type} is {size} bytes, over {MAX_EVENT_BYTES}; split the run into smaller suites.")


def run_events(
    run_id: str,
    suite: str,
    subject: EnvelopeSubject,
    fixture: EnvelopeFixture,
    observations: Sequence[CaseObservation],
    results: Sequence[CaseResult],
    subject_version: str | None = None,
    attempt: int = 1,
    episode: EnvelopeEpisode | None = None,
) -> tuple[ConformanceObservedData, ConformanceJudgedData]:
    """The run's ``conformance.observed`` and ``conformance.judged`` data, both validated.

    The judgement cites the observation as the first event on ``conformance:<run id>``. An
    ``episode`` run names the export it judged in both.
    """
    observed: ConformanceObservedData = {
        "runId": run_id,
        "attempt": attempt,
        "suite": suite,
        "subject": subject,
        "fixture": fixture,
        "runner": RUNNER,  # type: ignore[typeddict-item]
        "cases": list(observations),
    }
    if subject_version is not None:
        observed["subjectVersion"] = subject_version
    if episode is not None:
        observed["episode"] = episode
    judged = judge_conformance_run(
        run_id, attempt, suite, subject, results, [{"streamId": stream_id(run_id), "streamVersion": 1}], f"lasm-core {lasm_core.__version__}", fixture=fixture, episode=episode
    )
    _checked("conformance.observed", observed)
    _checked("conformance.judged", judged)
    return observed, judged


def stream_id(run_id: str) -> str:
    return f"conformance:{run_id}"


def ledger_batch(run_id: str, observed: ConformanceObservedData, judged: ConformanceJudgedData) -> list[dict[str, Any]]:
    """The two appends, in rastro's wire shape: the observation at version 1, then the judgement."""
    events = [("observed", "conformance.observed", observed), ("judged", "conformance.judged", judged)]
    return [
        {
            "stream_id": stream_id(run_id),
            "expected_version": version,
            "events": [{"event_id": f"{kind}:{run_id}", "type": event_type, "schema_version": 1, "data": {"inline": data}}],
        }
        for version, (kind, event_type, data) in enumerate(events)
    ]


def publish(ledger: Subject, run_id: str, observed: ConformanceObservedData, judged: ConformanceJudgedData, credential: str = "conformance") -> list[Observation]:
    """Append the observation, then the judgement, under ``credential``. Stops at the first refusal.

    Publishing the same run again answers both appends as replays, so a retry after a lost
    acknowledgement is safe.
    """
    answers: list[Observation] = []
    for index, append in enumerate(ledger_batch(run_id, observed, judged)):
        answer = ledger({"step": index, "call": "append", "input": append, "credential": credential})
        answers.append(answer)
        if answer["outcome"] != "ok":
            break
    return answers


def write_events(directory: Path, run_id: str, observed: ConformanceObservedData, judged: ConformanceJudgedData) -> list[Path]:
    directory.mkdir(parents=True, exist_ok=True)
    paths = [directory / f"{run_id}.observed.json", directory / f"{run_id}.judged.json"]
    for path, data in zip(paths, (observed, judged)):
        path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return paths
