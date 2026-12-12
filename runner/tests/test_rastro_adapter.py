"""The ledger-storage suite, driven over HTTP against an in-memory rastro: correct and faulty."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from auto_bench_runner.cli import main
from auto_bench_runner.rastro import RastroLedger, run_file
from fake_rastro import CREDENTIALS, serve
from lasm_core.conformance_fixtures import validate_fixture_file

REPO = Path(__file__).parents[2]
SUITE: dict[str, Any] = json.loads((REPO / "fixtures" / "ledger-storage.json").read_text(encoding="utf-8"))


def test_the_suite_is_valid() -> None:
    assert validate_fixture_file(SUITE)["findings"] == []


def test_the_published_contract_is_the_suite() -> None:
    """Rastro acks the suite by its Reffy copy's digest, so the copy must be the suite byte for byte."""
    published = REPO / ".reffy" / "artifacts" / "reconstitution-fixtures-ledger-storage.json"
    assert published.read_bytes() == (REPO / "fixtures" / "ledger-storage.json").read_bytes()


def test_a_correct_ledger_passes_every_case_and_seed() -> None:
    with serve() as endpoint:
        results = run_file(SUITE, RastroLedger(endpoint, CREDENTIALS), "fake-rastro", deadline=5)
    failures = [(r["caseId"], r.get("seed"), r.get("difference")) for r in results if r["result"] != "pass"]
    assert failures == []
    assert len(results) == 10 + 3


def test_the_faulty_reference_ledger_fails_the_safe_read_schedule() -> None:
    with serve(faulty=True) as endpoint:
        results = run_file(SUITE, RastroLedger(endpoint, CREDENTIALS), "faulty-rastro", deadline=5)
    schedules = [r for r in results if "seed" in r]
    assert schedules and all(r["result"] == "fail" for r in schedules)
    assert all(any("skipped" in f["message"] for f in r.get("invariantFailures", [])) for r in schedules)
    # Step cases don't read the global log, so the faulty index doesn't affect them.
    assert all(r["result"] == "pass" for r in results if "seed" not in r)


def test_an_unreachable_ledger_is_cannot_tell_not_fail() -> None:
    ledger = RastroLedger("http://127.0.0.1:9", CREDENTIALS, timeout=0.5)
    (result,) = run_file({**SUITE, "cases": SUITE["cases"][:1]}, ledger, "down")
    assert result["result"] == "cannot-tell"


def test_an_unconfigured_principal_is_a_configuration_error() -> None:
    with serve() as endpoint, pytest.raises(ValueError, match="writer-b"):
        run_file({**SUITE, "cases": [SUITE["cases"][4]]}, RastroLedger(endpoint, {"default": "t-default"}), "x")


def test_the_cli_exit_status(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    credentials = tmp_path / "credentials.json"
    credentials.write_text(json.dumps(CREDENTIALS))
    fixtures = tmp_path / "suite.json"
    fixtures.write_text(json.dumps({**SUITE, "cases": SUITE["cases"][:3]}))
    with serve() as endpoint:
        assert main(["--fixtures", str(fixtures), "--endpoint", endpoint, "--credentials", str(credentials), "--subject-id", "fake"]) == 0
    assert [r["result"] for r in json.loads(capsys.readouterr().out)["results"]] == ["pass"] * 3
