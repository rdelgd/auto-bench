"""Conformance result events and the envelope they share with patchrig's evidence.

A conformance run is recorded as a measurement and a separate verdict, as patchrig records its
checks: ``conformance.observed`` holds what was sent and observed for each case, and
``conformance.judged`` holds each case's result and the run's verdict, citing the observations
it judged. Both carry the shared envelope (``subject``, ``episode``, ``fixture``, ``cites``),
which ``evidence.recorded`` version 3 carries too, so the two join without mapping.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Literal, NotRequired, TypeAlias, TypedDict

from .conformance_fixtures import CaseResult
from .domain import JsonValue
from .ledger import LedgerEventRef

FixtureProvenance: TypeAlias = Literal["generated", "authored-fictional", "converted"]
ConformanceVerdict: TypeAlias = Literal["holds", "fails", "cannot-tell"]


class EnvelopeSubject(TypedDict):
    """The application instance under test."""

    applicationId: str
    kind: str


class EnvelopeEpisode(TypedDict):
    """The episode the evidence is about: its id and its export's digest."""

    episodeId: str
    exportDigest: str


class EnvelopeFixture(TypedDict):
    format: str
    digest: str
    provenance: FixtureProvenance
    seed: NotRequired[int]


class ConformanceRunner(TypedDict):
    name: str
    version: str


class CaseObservation(TypedDict):
    caseId: str
    steps: Sequence[Mapping[str, JsonValue]]
    seed: NotRequired[int]


class ConformanceObservedData(TypedDict):
    runId: str
    attempt: int
    suite: str
    subject: EnvelopeSubject
    fixture: EnvelopeFixture
    runner: ConformanceRunner
    cases: Sequence[CaseObservation]
    subjectVersion: NotRequired[str]
    episode: NotRequired[EnvelopeEpisode]
    cites: NotRequired[Sequence[LedgerEventRef]]


# ``pass`` is a Python keyword, so this record takes the functional form.
CaseCounts = TypedDict("CaseCounts", {"pass": int, "fail": int, "cannotTell": int, "notApplicable": int})


class ConformanceJudgedData(TypedDict):
    runId: str
    attempt: int
    suite: str
    subject: EnvelopeSubject
    judgedBy: str
    verdict: ConformanceVerdict
    counts: CaseCounts
    results: Sequence[Mapping[str, JsonValue]]
    cites: Sequence[LedgerEventRef]
    fixture: NotRequired[EnvelopeFixture]
    episode: NotRequired[EnvelopeEpisode]


_RESULT_KEYS = ("caseId", "result", "seed", "failedStep", "difference", "invariantFailures", "subsetSteps", "deviationsApplied")
_COUNT_KEYS = {"pass": "pass", "fail": "fail", "cannot-tell": "cannotTell", "not-applicable": "notApplicable"}


def conformance_verdict(results: Sequence[CaseResult]) -> ConformanceVerdict:
    """``fails`` if any case failed; ``holds`` if every case passed or did not apply and at least
    one passed; otherwise ``cannot-tell``."""
    outcomes = {result["result"] for result in results}
    if "fail" in outcomes:
        return "fails"
    if "pass" in outcomes and outcomes <= {"pass", "not-applicable"}:
        return "holds"
    return "cannot-tell"


def judge_conformance_run(
    run_id: str,
    attempt: int,
    suite: str,
    subject: EnvelopeSubject,
    results: Sequence[CaseResult],
    observations: Sequence[LedgerEventRef],
    judged_by: str,
    fixture: EnvelopeFixture | None = None,
    episode: EnvelopeEpisode | None = None,
) -> ConformanceJudgedData:
    """The ``conformance.judged`` data for a run, citing the ``conformance.observed`` events it judged.

    ``judged_by`` names what judged the results, such as ``lasm-core 0.9.0``. The results are the
    fixture driver's case results; the subject named in each is the run's ``subject``.
    """
    counts: dict[str, int] = dict.fromkeys(_COUNT_KEYS.values(), 0)
    for result in results:
        counts[_COUNT_KEYS[result["result"]]] += 1
    data: ConformanceJudgedData = {
        "runId": run_id,
        "attempt": attempt,
        "suite": suite,
        "subject": subject,
        "judgedBy": judged_by,
        "verdict": conformance_verdict(results),
        "counts": counts,  # type: ignore[typeddict-item]
        "results": [{key: result[key] for key in _RESULT_KEYS if key in result} for result in results],  # type: ignore[literal-required]
        "cites": list(observations),
    }
    if fixture is not None:
        data["fixture"] = fixture
    if episode is not None:
        data["episode"] = episode
    return data
