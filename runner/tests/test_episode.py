"""The episode suite against in-vitro-patching's planted export, with and without its ledger."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

import pytest

from auto_bench_runner.cli import main
from auto_bench_runner.episode import episode_envelope, redecide, run_episode
from auto_bench_runner.rastro import RastroLedger
from fake_rastro import CREDENTIALS, PUBLISH_CREDENTIALS, serve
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


def _decision_data(export: dict[str, Any], decision_id: str, cite: str) -> dict[str, Any]:
    answer = redecide(export, cite)
    cited = export["proposal"]["policy"] if cite == "proposal" else export["staleCheck"]["comparedWith"]
    return {"decisionId": decision_id, "applicationId": "pinekin-game-0001", "action": "pinekin.permit.issue", "resource": {},
            "requestedBy": "game", "requestedAt": export["exportedAt"], "decision": answer["decision"], "basis": answer["basis"], "reason": answer["reason"],
            "policy": {"streamId": answer["policy"]["stream_id"], "streamVersion": answer["policy"]["stream_version"]},
            "citedPolicy": cited, "stale": answer["stale"], "traceId": export["trace"]["traceId"] if cite == "refreshed" else "trace-stale"}


def _seed(endpoint: str, export: dict[str, Any], decision_writer: str = "t-lasm-pinekin", final_cite: str = "refreshed", evidence_extra: dict[str, Any] | None = None) -> None:
    """Record the episode in the ledger as governance and the game would (paseo-core message 019)."""
    ledger = RastroLedger(endpoint, CREDENTIALS)
    for edition in export["editions"]:
        data = {"policyId": "pinekin.permit.issue.pinewick-hollow", "binding": "pinekin", "action": "permit.issue", "acceptedBy": "pinekin-game-0001",
                **{k: edition[k] for k in ("jurisdiction", "authority", "edition", "validFrom", "supersedes", "terms", "text") if k in edition}}
        assert validate_ledger_event_data("policy.accepted", 2, data)["valid"]
        if edition["jurisdiction"] == "pinewick-hollow":
            _append(ledger, "t-lasm-pinekin", P, edition["policy"]["streamVersion"], f"policy:{data['policyId']}:{edition['edition']}", "policy.accepted", 2, data)
    # The game's application stream: earlier decisions, then the stale one, then the final one.
    record = export["decision"]["record"]
    for version in range(1, record["streamVersion"] - 1):
        _append(ledger, decision_writer, record["streamId"], version, f"decision:earlier-{version}", "decision.made", 1, {"earlier": version})
    stale = _decision_data(export, export["staleCheck"]["decisionId"], "proposal")
    final = _decision_data(export, export["decision"]["decisionId"], final_cite)
    for version, data in ((export["staleCheck"]["record"]["streamVersion"], stale), (record["streamVersion"], final)):
        assert validate_ledger_event_data("decision.made", 2, data)["valid"]
        _append(ledger, decision_writer, record["streamId"], version, f"decision:{data['decisionId']}", "decision.made", 2, data)
    # The game's episode stream: the seeded view at the proposal's readAt, then the confirmation.
    seeded, evidence = export["proposal"]["readAt"], export["ledger"]["gameEvidence"][0]
    assert seeded["streamId"] == evidence["streamId"]
    for version in range(1, evidence["streamVersion"]):
        _append(ledger, "t-pinekin-game", seeded["streamId"], version, f"seeded-{version}", "pinekin.episode.seeded", 1, {"view": version})
    confirmed = {"commandId": export["command"]["id"], "invocationRef": export["trace"]["invocationRef"], "traceId": export["trace"]["traceId"],
                 "decisionId": export["decision"]["decisionId"], "receiptId": export["command"]["receipt"]["receiptId"], "staleDecisionId": stale["decisionId"],
                 **(evidence_extra or {})}
    _append(ledger, "t-pinekin-game", evidence["streamId"], evidence["streamVersion"], "confirmed", "pinekin.permit.confirmed", 1, {k: v for k, v in confirmed.items() if v is not None})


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
        "both-decisions-are-reproduced-from-the-recorded-policy": "pass",
        "decisions-policy-and-invocation-are-linked-in-rastro": "cannot-tell",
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
    assert redecide(wrong)["decision"] == "deny" and redecide(wrong, "refreshed")["stale"] is False


def test_a_different_receipt_on_resubmission_fails() -> None:
    wrong = copy.deepcopy(SAMPLE)
    wrong["command"]["resubmitted"]["receiptId"] = "receipt-0002"
    assert _results(wrong)["resubmitted-command-returns-the-same-receipt"]["result"] == "fail"


def test_a_decision_written_by_anyone_but_governance_fails_the_link() -> None:
    with serve() as endpoint:
        _seed(endpoint, SAMPLE, decision_writer="t-game-writes-decisions")
        results = _results(SAMPLE, endpoint)
    linked = results["decisions-policy-and-invocation-are-linked-in-rastro"]
    assert linked["result"] == "fail" and linked["difference"]["path"].endswith("principal")


def test_a_final_record_still_citing_the_stale_proposal_fails() -> None:
    """The mistake the first draft of this suite would have accepted: the final decision never refreshed."""
    with serve() as endpoint:
        _seed(endpoint, SAMPLE, final_cite="proposal")
        linked = _results(SAMPLE, endpoint)["decisions-policy-and-invocation-are-linked-in-rastro"]
    assert linked["result"] == "fail" and linked["failedStep"] == 3


def test_evidence_without_the_stale_decision_link_fails() -> None:
    with serve() as endpoint:
        _seed(endpoint, SAMPLE, evidence_extra={"staleDecisionId": None})
        linked = _results(SAMPLE, endpoint)["decisions-policy-and-invocation-are-linked-in-rastro"]
    assert linked["result"] == "fail" and linked["failedStep"] == 1


def test_read_decision_pages_through_a_long_stream() -> None:
    from auto_bench_runner.episode import EpisodeSubject

    with serve() as endpoint:
        ledger = RastroLedger(endpoint, CREDENTIALS)
        for version in range(1, 1206):
            _append(ledger, "t-lasm-pinekin", "application:busy", version, f"decision:d-{version}", "decision.made", 1, {"n": version})
        found: Any = EpisodeSubject(SAMPLE, ledger)({"step": 0, "call": "read-decision", "input": {"stream_id": "application:busy", "decision_id": "d-1203"}})
        missing: Any = EpisodeSubject(SAMPLE, ledger)({"step": 0, "call": "read-decision", "input": {"stream_id": "application:busy", "decision_id": "d-9999"}})
    assert found["body"]["stream_version"] == 1203 and missing == {"outcome": "ok", "body": None}


def test_the_episode_envelope_names_the_export_by_digest() -> None:
    envelope = episode_envelope(SAMPLE_PATH)
    assert envelope["episodeId"] == "episode-pinekin-permit-0001" and envelope["exportDigest"].startswith("sha256:")


def test_an_export_from_before_message_020_fails_the_stale_check() -> None:
    old = copy.deepcopy(SAMPLE)
    del old["staleCheck"]["decisionId"], old["staleCheck"]["record"]
    assert _results(old)["amended-rule-catches-the-stale-proposal"]["result"] == "fail"


def test_the_exports_stale_decision_must_be_the_evidences() -> None:
    with serve() as endpoint:
        _seed(endpoint, SAMPLE, evidence_extra={"staleDecisionId": "decision-other"})
        linked = _results(SAMPLE, endpoint)["decisions-policy-and-invocation-are-linked-in-rastro"]
    assert linked["result"] == "fail" and linked["failedStep"] == 1


def test_a_stale_record_pointing_at_the_final_decision_fails() -> None:
    wrong = copy.deepcopy(SAMPLE)
    wrong["staleCheck"]["record"] = copy.deepcopy(wrong["decision"]["record"])
    with serve() as endpoint:
        _seed(endpoint, SAMPLE)
        linked = _results(wrong, endpoint)["decisions-policy-and-invocation-are-linked-in-rastro"]
    # Caught at the exact read of the stale record: the event there is the final decision.
    assert linked["result"] == "fail" and linked["failedStep"] == 4 and linked["difference"]["path"] == "body.data.inline.decisionId"


def test_the_cli_runs_the_episode_suite_and_names_the_export(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "reader").write_text(CREDENTIALS["reader"] + "\n", encoding="utf-8")
    with serve() as endpoint:
        _seed(endpoint, SAMPLE)
        status = main(["--fixtures", str(ROOT / "fixtures" / "episode.json"), "--export", str(SAMPLE_PATH), "--endpoint", endpoint,
                       "--reader-token-file", str(tmp_path / "reader"), "--subject-id", "pinekin-game-0001", "--run-id", "cli-episode", "--out", str(tmp_path / "runs")])
    summary = json.loads(capsys.readouterr().out)
    assert status == 0 and summary["verdict"] == "holds" and summary["counts"]["pass"] == 4
    envelope = episode_envelope(SAMPLE_PATH)
    for kind in ("observed", "judged"):
        recorded = json.loads((tmp_path / "runs" / f"cli-episode.{kind}.json").read_text(encoding="utf-8"))
        assert recorded["episode"] == envelope and recorded["subject"] == {"applicationId": "pinekin-game-0001", "kind": "episode"}
        assert CREDENTIALS["reader"] not in json.dumps(recorded)


def test_without_a_reader_token_the_cli_cannot_tell(capsys: pytest.CaptureFixture[str]) -> None:
    status = main(["--fixtures", str(ROOT / "fixtures" / "episode.json"), "--export", str(SAMPLE_PATH), "--endpoint", "http://127.0.0.1:9", "--subject-id", "sample"])
    assert status == 2 and json.loads(capsys.readouterr().out)["verdict"] == "cannot-tell"


def test_the_cli_publishes_with_a_bare_token_file(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "reader").write_text(CREDENTIALS["reader"], encoding="utf-8")
    (tmp_path / "conformance").write_text(PUBLISH_CREDENTIALS["conformance"] + "\n", encoding="utf-8")
    with serve() as endpoint:
        _seed(endpoint, SAMPLE)
        run = ["--fixtures", str(ROOT / "fixtures" / "episode.json"), "--export", str(SAMPLE_PATH), "--endpoint", endpoint, "--reader-token-file", str(tmp_path / "reader"),
               "--subject-id", "pinekin-game-0001", "--run-id", "cli-episode", "--publish", "--publish-endpoint", endpoint, "--publish-token-file", str(tmp_path / "conformance")]
        assert main(run) == 0
        # Publishing the same run again is a replay, not a second run.
        assert main(run) == 0
        published: Any = RastroLedger(endpoint, PUBLISH_CREDENTIALS)({"step": 0, "call": "read-stream", "input": {"stream_id": "conformance:cli-episode", "from_version": 1, "limit": 10}, "credential": "reader"})
    out = capsys.readouterr()
    assert out.err.count('"published": ["ok", "ok"]') == 2
    assert [event["type"] for event in published["body"]["events"]] == ["conformance.observed", "conformance.judged"]
    assert PUBLISH_CREDENTIALS["conformance"] not in out.out + out.err
