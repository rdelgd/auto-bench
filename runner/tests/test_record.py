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


def test_two_executions_under_one_run_id_do_not_collide() -> None:
    """The mistake behind conformance:ledger-storage-20261218T234442Z: a rerun under the same run
    id appended to the first execution's probe streams, and every append came back a replay."""
    with serve() as endpoint:
        first, _ = _ledger_run(endpoint, "run-same")
        second, _ = _ledger_run(endpoint, "run-same")
    assert {r["result"] for r in first + second} == {"pass"}
    assert isolate_streams(LEDGER_SUITE, "r", nonce="n") == isolate_streams(LEDGER_SUITE, "r", nonce="n")
    assert isolate_streams(LEDGER_SUITE, "r") != isolate_streams(LEDGER_SUITE, "r")


def _cli_ledger_run(tmp_path: Path, ledger: str, run_id: str, *extra: str) -> int:
    (tmp_path / "creds.json").write_text(json.dumps(CREDENTIALS))
    return main(["--fixtures", str(ROOT / "fixtures" / "ledger-storage.json"), "--endpoint", ledger, "--credentials", str(tmp_path / "creds.json"),
                 "--subject-id", "fake-sandbox", "--seed", "1", "--run-id", run_id, "--out", str(tmp_path / "runs"), *extra])


def test_a_recorded_run_is_never_overwritten_or_rerun(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    with serve() as ledger:
        assert _cli_ledger_run(tmp_path, ledger, "kept") == 0
        recorded = (tmp_path / "runs" / "kept.judged.json").read_text()
        assert _cli_ledger_run(tmp_path, ledger, "kept") == 2
    assert "Not run: kept is already recorded" in capsys.readouterr().err
    assert (tmp_path / "runs" / "kept.judged.json").read_text() == recorded


def test_publish_recorded_appends_the_reviewed_run_without_running(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "conformance").write_text(PUBLISH_CREDENTIALS["conformance"])
    publishing = ["--publish-endpoint", "", "--publish-token-file", str(tmp_path / "conformance")]
    with serve() as ledger:
        assert _cli_ledger_run(tmp_path, ledger, "reviewed") == 0
        observed = json.loads((tmp_path / "runs" / "reviewed.observed.json").read_text())
        judged = json.loads((tmp_path / "runs" / "reviewed.judged.json").read_text())
        publishing[1] = ledger
        recorded = ["--publish-recorded", str(tmp_path / "runs"), "--run-id", "reviewed", *publishing]
        assert main(recorded) == 0
        # Again is a replay: the same two events, not a second run.
        assert main(recorded) == 0
        stream: Any = RastroLedger(ledger, PUBLISH_CREDENTIALS)({"step": 0, "call": "read-stream", "input": {"stream_id": "conformance:reviewed", "from_version": 1, "limit": 10}, "credential": "reader"})
    assert [event["data"]["inline"] for event in stream["body"]["events"]] == [observed, judged]
    assert capsys.readouterr().err.count('"published": ["ok", "ok"]') == 2


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda o, j: j.update(verdict="fails"), "don't follow from its case results"),
        (lambda o, j: j["results"][0].update(result="fail"), "don't follow from its case results"),
        (lambda o, j: j.update(runId="other"), "disagree on runId"),
        (lambda o, j: j.update(cites=[{"streamId": "conformance:other", "streamVersion": 1}]), "doesn't cite"),
    ],
)
def test_publish_recorded_refuses_a_run_that_does_not_hang_together(tmp_path: Path, capsys: pytest.CaptureFixture[str], change: Any, message: str) -> None:
    (tmp_path / "conformance").write_text(PUBLISH_CREDENTIALS["conformance"])
    with serve() as ledger:
        assert _cli_ledger_run(tmp_path, ledger, "edited") == 0
        paths = [tmp_path / "runs" / f"edited.{kind}.json" for kind in ("observed", "judged")]
        observed, judged = (json.loads(path.read_text()) for path in paths)
        change(observed, judged)
        paths[1].write_text(json.dumps(judged))
        status = main(["--publish-recorded", str(tmp_path / "runs"), "--run-id", "edited", "--publish-endpoint", ledger, "--publish-token-file", str(tmp_path / "conformance")])
        stream: Any = RastroLedger(ledger, PUBLISH_CREDENTIALS)({"step": 0, "call": "read-stream", "input": {"stream_id": "conformance:edited", "from_version": 1, "limit": 10}, "credential": "reader"})
    err = capsys.readouterr().err
    assert status == 2 and "Not published" in err and message in err
    assert stream["body"]["events"] == []


def test_observations_name_the_installed_runner() -> None:
    import importlib.metadata
    import tomllib

    declared = tomllib.loads((ROOT / "runner" / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    with serve() as endpoint:
        results, observations = _ledger_run(endpoint, "run-version")
    observed, _ = run_events("run-version", "ledger-storage", SUBJECT, fixture_envelope(ROOT / "fixtures" / "ledger-storage.json", "converted"), observations, results)  # type: ignore[arg-type]
    assert observed["runner"] == {"name": "auto-bench-runner", "version": importlib.metadata.version("auto-bench-runner")}
    assert observed["runner"]["version"] == declared
