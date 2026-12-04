"""Recording observations, building the two conformance events, and publishing them."""

from __future__ import annotations

import json
import uuid
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest

import fake_governance
from auto_bench_runner.cli import main
from auto_bench_runner.governance import GovernanceInstance, conformance_instance, run_suite
from auto_bench_runner.rastro import RastroLedger, run_file
from auto_bench_runner.record import MAX_EVENT_BYTES, fixture_envelope, isolate_streams, publish, run_events
from fake_rastro import CREDENTIALS, PUBLISH_CREDENTIALS, serve
from lasm_core import CaseObservation, validate_ledger_event_data

ROOT = Path(__file__).parents[2]
LEDGER_SUITE: dict[str, Any] = json.loads((ROOT / "fixtures" / "ledger-storage.json").read_text(encoding="utf-8"))
DECISION_SUITE: dict[str, Any] = json.loads((ROOT / "tests" / "conformance" / "governance-decision.json").read_text(encoding="utf-8"))
SUBJECT = {"applicationId": "fake-sandbox", "kind": "ledger"}


def _ledger_run(endpoint: str, run_id: str) -> tuple[list[Any], list[Any]]:
    observations: list[Any] = []
    results = run_file(isolate_streams(LEDGER_SUITE, run_id), RastroLedger(endpoint, CREDENTIALS), "fake", deadline=5, observations=observations)
    return results, observations


def test_every_step_and_seed_is_recorded_in_result_order_without_secrets() -> None:
    with serve() as endpoint:
        results, observations = _ledger_run(endpoint, "run-a")
    assert [o["caseId"] for o in observations] == [r["caseId"] for r in results]
    assert [o.get("seed") for o in observations] == [r.get("seed") for r in results]
    step_cases = [c for c in LEDGER_SUITE["cases"] if "steps" in c]
    assert [len(o["steps"]) for o in observations[: len(step_cases)]] == [len(c["steps"]) for c in step_cases]
    first = observations[0]["steps"][0]
    assert (first["call"], first["outcome"], first["body"]) == ("append", "ok", {"first_version": 1, "last_version": 2, "replayed": False})
    assert observations[-1]["steps"][0]["call"] == "schedule" and observations[-1]["steps"][0]["observed"]["readerStart"] >= 0
    recorded = json.dumps(observations)
    assert all(bearer not in recorded for bearer in CREDENTIALS.values())
    assert '"credential": "writer-b"' in recorded


def test_two_runs_share_a_sandbox_without_colliding() -> None:
    with serve() as endpoint:
        first, _ = _ledger_run(endpoint, "run-a")
        second, _ = _ledger_run(endpoint, "run-b")
    assert {r["result"] for r in first + second} == {"pass"}


def test_events_are_built_validated_and_published_idempotently() -> None:
    with serve() as endpoint:
        results, observations = _ledger_run(endpoint, "run-c")
        fixture = fixture_envelope(ROOT / "fixtures" / "ledger-storage.json", "converted")
        observed, judged = run_events("run-c", "ledger-storage", SUBJECT, fixture, observations, results, "fake 1")  # type: ignore[arg-type]
        assert validate_ledger_event_data("conformance.observed", 1, observed)["valid"]
        assert judged["verdict"] == "holds" and judged["cites"] == [{"streamId": "conformance:run-c", "streamVersion": 1}]
        publisher = RastroLedger(endpoint, PUBLISH_CREDENTIALS)
        answers: list[Any] = publish(publisher, "run-c", observed, judged)
        assert [a["body"] for a in answers] == [
            {"first_version": 1, "last_version": 1, "replayed": False},
            {"first_version": 2, "last_version": 2, "replayed": False},
        ]
        again: list[Any] = publish(publisher, "run-c", observed, judged)
        assert [a["body"]["replayed"] for a in again] == [True, True]
        read: Any = publisher({"step": 0, "call": "read-stream", "input": {"stream_id": "conformance:run-c"}})
        stream = read["body"]["events"]
    assert [(e["event_id"], e["type"], e["principal"]) for e in stream] == [
        ("observed:run-c", "conformance.observed", "auto-bench-conformance"),
        ("judged:run-c", "conformance.judged", "auto-bench-conformance"),
    ]
    assert stream[1]["data"]["inline"] == json.loads(json.dumps(judged))


def test_publishing_without_the_grant_stops_at_the_observation() -> None:
    with serve() as endpoint:
        results, observations = _ledger_run(endpoint, "run-d")
        observed, judged = run_events("run-d", "ledger-storage", SUBJECT, fixture_envelope(ROOT / "fixtures" / "ledger-storage.json", "converted"), observations, results)  # type: ignore[arg-type]
        answers = publish(RastroLedger(endpoint, {"conformance": "t-default"}), "run-d", observed, judged)
    assert [a["outcome"] for a in answers] == ["unauthorized"]


def test_an_oversized_observation_is_refused() -> None:
    huge: list[CaseObservation] = [{"caseId": "c", "steps": [{"call": "append", "body": "x" * (MAX_EVENT_BYTES + 1)}]}]
    with pytest.raises(ValueError, match="over"):
        run_events("r", "ledger-storage", SUBJECT, {"format": "f", "digest": "d", "provenance": "converted"}, huge, [])  # type: ignore[arg-type]


def test_governance_observations_leave_out_seeding() -> None:
    observations: list[CaseObservation] = []
    with fake_governance.serve() as endpoint:

        def provision(case: Mapping[str, Any]) -> GovernanceInstance | None:
            return conformance_instance(endpoint, fake_governance.MANAGEMENT, f"conformance-{case['id']}-{uuid.uuid4().hex[:6]}")

        results = run_suite(DECISION_SUITE, "fake", provision, observations)
    assert {r["result"] for r in results} == {"pass"}
    assert [len(o["steps"]) for o in observations] == [len(c["steps"]) for c in DECISION_SUITE["cases"]]
    assert fake_governance.MANAGEMENT not in json.dumps(observations)


def test_the_cli_records_and_publishes_both_suite_kinds(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "creds.json").write_text(json.dumps(CREDENTIALS))
    (tmp_path / "publish.json").write_text(json.dumps(PUBLISH_CREDENTIALS))
    (tmp_path / "manage").write_text(fake_governance.MANAGEMENT)
    suite = tmp_path / "decision.json"
    kept = DECISION_SUITE["cases"][:3]
    names = {case["id"] for case in kept}
    suite.write_text(json.dumps({**DECISION_SUITE, "cases": kept, "deviations": [d for d in DECISION_SUITE["deviations"] if d["case"] in names]}))
    with serve() as ledger, fake_governance.serve() as governance:
        publishing = ["--publish", "--publish-endpoint", ledger, "--publish-credentials", str(tmp_path / "publish.json"), "--out", str(tmp_path / "runs")]
        assert main(["--fixtures", str(ROOT / "fixtures" / "ledger-storage.json"), "--endpoint", ledger, "--credentials", str(tmp_path / "creds.json"), "--subject-id", "fake-sandbox", "--seed", "1", "--run-id", "cli-ledger", *publishing]) == 0
        assert main(["--fixtures", str(suite), "--endpoint", governance, "--management-token-file", str(tmp_path / "manage"), "--subject-id", "fake-governance", "--run-id", "cli-gov", *publishing]) == 0
    out = capsys.readouterr()
    decoder, text, verdicts = json.JSONDecoder(), out.out.strip(), []
    while text:
        document, end = decoder.raw_decode(text)
        verdicts.append(document["verdict"])
        text = text[end:].strip()
    assert verdicts == ["holds", "holds"]
    assert sorted(path.name for path in (tmp_path / "runs").iterdir()) == ["cli-gov.judged.json", "cli-gov.observed.json", "cli-ledger.judged.json", "cli-ledger.observed.json"]
    assert out.err.count('"published": ["ok", "ok"]') == 2
    assert all(secret not in out.out + out.err for secret in [*CREDENTIALS.values(), fake_governance.MANAGEMENT])
