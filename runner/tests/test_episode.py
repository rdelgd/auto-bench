"""The episode suite against in-vitro-patching's planted export, with and without its ledger."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

from auto_bench_runner.episode import episode_envelope, redecide, run_episode
from auto_bench_runner.rastro import RastroLedger
from fake_rastro import CREDENTIALS, serve
from lasm_core import validate_ledger_event_data
from lasm_core.conformance_fixtures import validate_fixture_file

ROOT = Path(__file__).parents[2]
SUITE: dict[str, Any] = json.loads((ROOT / "fixtures" / "episode.json").read_text(encoding="utf-8"))
SAMPLE_PATH = ROOT / "tests" / "conformance" / "pinekin-episode-sample.json"
SAMPLE: dict[str, Any] = json.loads(SAMPLE_PATH.read_text(encoding="utf-8"))
P = "policy:pinekin.permit.issue.pinewick-hollow"


def _append(ledger: RastroLedger, bearer: str, stream: str, version: int, event_id: str, event_type: str, schema: int, data: Any) -> None:
    ledger.credentials["seed"] = bearer
    answer = ledger({"step": 0, "call": "append", "input": {"stream_id": stream, "expected_version": version - 1, "events": [
        {"event_id": event_id, "type": event_type, "schema_version": schema, "data": {"inline": data}}]}, "credential": "seed"})
    assert answer["outcome"] == "ok", answer


def _seed(endpoint: str, export: dict[str, Any], decision_writer: str = "t-lasm-pinekin") -> None:
    """Record the episode in the ledger as governance and the game would have."""
    ledger = RastroLedger(endpoint, CREDENTIALS)
    for edition in export["editions"]:
        data = {"policyId": "pinekin.permit.issue.pinewick-hollow", "binding": "pinekin", "action": "permit.issue", "acceptedBy": "pinekin-game-0001",
                **{k: edition[k] for k in ("jurisdiction", "authority", "edition", "validFrom", "supersedes", "terms", "text") if k in edition}}
        assert validate_ledger_event_data("policy.accepted", 2, data)["valid"]
        if edition["jurisdiction"] == "pinewick-hollow":
            _append(ledger, "t-lasm-pinekin", P, edition["policy"]["streamVersion"], f"policy:{data['policyId']}:{edition['edition']}", "policy.accepted", 2, data)
    record = export["decision"]["record"]
    for version in range(1, record["streamVersion"]):
        _append(ledger, decision_writer, record["streamId"], version, f"decision:earlier-{version}", "decision.made", 1, {"earlier": version})
    answer = redecide(export)
    decided = {"decisionId": export["decision"]["decisionId"], "applicationId": "pinekin-game-0001", "action": "pinekin.permit.issue",
               "resource": {}, "requestedBy": "game", "requestedAt": export["exportedAt"], "decision": export["decision"]["answer"], "basis": answer["basis"],
               "reason": export["decision"].get("reason", ""), "policy": export["decision"]["policy"], "citedPolicy": export["proposal"]["policy"],
               "stale": True, "traceId": export["trace"]["traceId"]}
    _append(ledger, decision_writer, record["streamId"], record["streamVersion"], f"decision:{decided['decisionId']}", "decision.made", 2, decided)
    evidence = export["ledger"]["gameEvidence"][0]
    for version in range(1, evidence["streamVersion"]):
        _append(ledger, "t-pinekin-game", evidence["streamId"], version, f"step-{version}", "pinekin.permit.step", 1, {"step": version})
    _append(ledger, "t-pinekin-game", evidence["streamId"], evidence["streamVersion"], "step-confirmed", "pinekin.permit.step", 1,
            {"invocationRef": export["trace"]["invocationRef"], "decisionId": export["decision"]["decisionId"], "receiptId": export["command"]["receipt"]["receiptId"]})


def _results(export: dict[str, Any], endpoint: str | None = None) -> dict[str, Any]:
    ledger = RastroLedger(endpoint, CREDENTIALS) if endpoint else None
    return {r["caseId"]: r for r in run_episode(SUITE, export, "sample", ledger)}


def test_the_suite_is_valid() -> None:
    assert validate_fixture_file(SUITE)["findings"] == []


def test_without_the_ledger_the_export_cases_pass_and_the_ledger_case_cannot_tell() -> None:
    results = _results(SAMPLE)
    assert {case: r["result"] for case, r in results.items()} == {
        "amended-rule-catches-the-stale-proposal": "pass",
        "resubmitted-command-returns-the-same-receipt": "pass",
        "recorded-decision-is-reproduced-from-the-recorded-policy": "pass",
        "decision-policy-and-invocation-are-linked-in-rastro": "cannot-tell",
    }


def test_a_faithfully_recorded_episode_passes_every_case() -> None:
    with serve() as endpoint:
        _seed(endpoint, SAMPLE)
        results = _results(SAMPLE, endpoint)
    assert [(case, r.get("difference")) for case, r in results.items() if r["result"] != "pass"] == []


def test_applying_the_base_edition_fails_and_is_not_reproduced() -> None:
    wrong = copy.deepcopy(SAMPLE)
    wrong["decision"].update(answer="allow", policy={"streamId": P, "streamVersion": 1})
    wrong["decision"].pop("reason")
    results = _results(wrong)
    assert results["amended-rule-catches-the-stale-proposal"]["result"] == "fail"
    # The recomputation still denies under edition 2: it reads the editions, not the recorded answer.
    assert redecide(wrong)["decision"] == "deny"


def test_a_different_receipt_on_resubmission_fails() -> None:
    wrong = copy.deepcopy(SAMPLE)
    wrong["command"]["resubmitted"]["receiptId"] = "receipt-0002"
    assert _results(wrong)["resubmitted-command-returns-the-same-receipt"]["result"] == "fail"


def test_a_decision_written_by_anyone_but_governance_fails_the_link() -> None:
    with serve() as endpoint:
        _seed(endpoint, SAMPLE, decision_writer="t-game-writes-decisions")
        results = _results(SAMPLE, endpoint)
    linked = results["decision-policy-and-invocation-are-linked-in-rastro"]
    assert linked["result"] == "fail" and linked["difference"]["path"].endswith("principal")


def test_the_episode_envelope_names_the_export_by_digest() -> None:
    envelope = episode_envelope(SAMPLE_PATH)
    assert envelope["episodeId"] == "episode-pinekin-permit-0001" and envelope["exportDigest"].startswith("sha256:")
