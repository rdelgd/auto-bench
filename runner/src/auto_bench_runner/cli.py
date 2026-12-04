"""``auto-bench-run``: run a conformance fixture file against a hosted subject and record the run.

    auto-bench-run --fixtures fixtures/ledger-storage.json \\
        --endpoint https://rastro.paseo.workers.dev/ledgers/conformance-sandbox \\
        --credentials ~/.config/auto-bench/sandbox-credentials.json --subject-id conformance-sandbox

    auto-bench-run --fixtures tests/conformance/governance-decision.json \\
        --endpoint https://lasm.paseo.workers.dev \\
        --management-token-file ~/.config/cloudflare/lasm-governance-management-token \\
        --subject-id lasm.paseo.workers.dev --out runs/

A ``ledger-storage`` file runs against a rastro ledger instance. ``--credentials`` is a JSON
file mapping the suite's principals (``default``, ``writer-b``, ``witness``, ``reader``) to bearer
credentials, and its ``test:`` streams are suffixed with the run id, so runs never collide. A
``governance-*`` file runs one fresh ``conformance-`` instance per case (D-018) under the
management bearer read from ``--management-token-file``.

``--out`` writes the run's ``conformance.observed`` and ``conformance.judged`` data. ``--publish``
appends both to ``conformance:<run id>`` on the ledger at ``--publish-endpoint``, using the
``conformance`` credential in ``--publish-credentials``. Keep every credential file outside the
repository; none is ever printed. The exit status is 0 when the verdict holds, 1 when it fails,
and 2 when it can't be told, or the run or its publishing could not complete.
"""

from __future__ import annotations

import argparse
import json
import sys
import uuid
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from lasm_core import CaseObservation, FixtureProvenance
from lasm_core.conformance_fixtures import validate_fixture_file

from .governance import GovernanceInstance, conformance_instance, run_suite
from .rastro import RastroLedger, run_file
from .record import fixture_envelope, isolate_streams, new_run_id, publish, run_events, write_events

SUBJECT_KINDS = {"ledger-storage": "ledger", "governance-decision": "governance", "governance-ledger": "governance"}


def _secrets(path: Path) -> dict[str, str]:
    return {name: str(value) for name, value in json.loads(path.expanduser().read_text(encoding="utf-8")).items()}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="auto-bench-run", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--fixtures", required=True, type=Path)
    parser.add_argument("--endpoint", required=True)
    parser.add_argument("--subject-id", required=True, help="the subject's application id, recorded in the events")
    parser.add_argument("--subject-version", help="the subject's version, if known")
    parser.add_argument("--credentials", type=Path, help="ledger-storage: principal name to bearer, as JSON")
    parser.add_argument("--management-token-file", type=Path, help="governance suites: the governance management bearer")
    parser.add_argument("--provenance", default="converted", choices=["generated", "authored-fictional", "converted"])
    parser.add_argument("--run-id", help="defaults to <suite>-<UTC time>")
    parser.add_argument("--deadline", type=float, default=30.0, help="seconds to wait for indexing after the writers finish")
    parser.add_argument("--seed", type=int, action="append", help="run only these schedule seeds")
    parser.add_argument("--out", type=Path, help="write the run's observed and judged events here")
    parser.add_argument("--publish", action="store_true", help="append the run's events to a ledger")
    parser.add_argument("--publish-endpoint", help="the ledger instance results are published to")
    parser.add_argument("--publish-credentials", type=Path, help="JSON holding a 'conformance' bearer for publishing")
    args = parser.parse_args(argv)

    document = json.loads(args.fixtures.read_text(encoding="utf-8"))
    validation = validate_fixture_file(document)
    if not validation["valid"]:
        print(json.dumps(validation, indent=2), file=sys.stderr)
        return 2
    suite = document["suite"]
    if suite not in SUBJECT_KINDS:
        print(f"auto-bench-run doesn't drive {suite} fixtures yet.", file=sys.stderr)
        return 2
    if args.publish and not (args.publish_endpoint and args.publish_credentials):
        parser.error("--publish needs --publish-endpoint and --publish-credentials")
    run_id = args.run_id or new_run_id(suite)
    observations: list[CaseObservation] = []

    if suite == "ledger-storage":
        if args.credentials is None:
            parser.error("ledger-storage needs --credentials")
        ledger = RastroLedger(args.endpoint, _secrets(args.credentials), timeout=20)
        results = run_file(isolate_streams(document, run_id), ledger, args.subject_id, args.deadline, args.seed, observations)
    else:
        if args.management_token_file is None:
            parser.error(f"{suite} needs --management-token-file")
        bearer = args.management_token_file.expanduser().read_text(encoding="utf-8").strip()

        def provision(case: Mapping[str, Any]) -> GovernanceInstance | None:
            return conformance_instance(args.endpoint, bearer, f"conformance-{case['id']}-{uuid.uuid4().hex[:6]}")

        results = run_suite(document, args.subject_id, provision, observations)

    provenance: FixtureProvenance = args.provenance
    observed, judged = run_events(
        run_id,
        suite,
        {"applicationId": args.subject_id, "kind": SUBJECT_KINDS[suite]},
        fixture_envelope(args.fixtures, provenance),
        observations,
        results,
        args.subject_version,
    )
    print(json.dumps({"runId": run_id, "verdict": judged["verdict"], "counts": judged["counts"], "results": judged["results"]}, indent=2))
    if args.out:
        for path in write_events(args.out, run_id, observed, judged):
            print(f"wrote {path}", file=sys.stderr)
    if args.publish:
        publisher = RastroLedger(args.publish_endpoint, _secrets(args.publish_credentials), timeout=20)
        answers = publish(publisher, run_id, observed, judged)
        print(json.dumps({"published": [answer["outcome"] for answer in answers], "stream": f"conformance:{run_id}"}), file=sys.stderr)
        if len(answers) != 2 or any(answer["outcome"] != "ok" for answer in answers):
            return 2
    return {"holds": 0, "fails": 1}.get(judged["verdict"], 2)


if __name__ == "__main__":
    raise SystemExit(main())
