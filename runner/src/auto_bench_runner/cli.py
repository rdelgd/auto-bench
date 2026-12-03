"""``auto-bench-run``: run a ledger-storage fixture file against a rastro ledger instance.

    auto-bench-run --fixtures fixtures/ledger-storage.json --endpoint https://… \\
        --credentials credentials.json --subject rastro-do

``credentials.json`` maps fixture principals to bearer credentials, for example
``{"default": "…", "writer-b": "…", "witness": "…", "reader": "…"}``. Keep it outside the
repository. Results are printed as JSON. The exit status is 0 when every case passes or is not
applicable, 1 when any fails, and 2 when none fails but some could not be told.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from lasm_core.conformance_fixtures import validate_fixture_file

from .rastro import RastroLedger, run_file


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="auto-bench-run", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--fixtures", required=True, type=Path)
    parser.add_argument("--endpoint", required=True)
    parser.add_argument("--credentials", required=True, type=Path)
    parser.add_argument("--subject", default="rastro")
    parser.add_argument("--deadline", type=float, default=30.0, help="seconds to wait for indexing after the writers finish")
    parser.add_argument("--seed", type=int, action="append", help="run only these schedule seeds")
    args = parser.parse_args(argv)

    document = json.loads(args.fixtures.read_text(encoding="utf-8"))
    validation = validate_fixture_file(document)
    if not validation["valid"]:
        print(json.dumps(validation, indent=2), file=sys.stderr)
        return 2
    if document["suite"] != "ledger-storage":
        print(f"auto-bench-run drives ledger-storage fixtures; this file is {document['suite']}.", file=sys.stderr)
        return 2
    ledger = RastroLedger(args.endpoint, json.loads(args.credentials.read_text(encoding="utf-8")))
    results = run_file(document, ledger, args.subject, args.deadline, args.seed)
    print(json.dumps(results, indent=2))
    verdicts = {result["result"] for result in results}
    return 1 if "fail" in verdicts else 2 if "cannot-tell" in verdicts else 0


if __name__ == "__main__":
    raise SystemExit(main())
