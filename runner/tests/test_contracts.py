"""The contracts Auto Bench publishes through Reffy match the files they describe."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

REPO = Path(__file__).parents[2]


def test_the_ledger_schema_contract_lists_every_schema_at_its_digest() -> None:
    contract = (REPO / ".reffy" / "artifacts" / "reconstitution-lasm-core-ledger-schemas.md").read_text(encoding="utf-8")
    listed = {f"{name}.v{version}.schema.json": digest for name, version, digest in re.findall(r"^\| `([\w.]+)` \| (\d+) \| `sha256:([0-9a-f]{64})` \|$", contract, re.M)}
    schemas = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in (REPO / "src" / "lasm_core" / "schemas" / "ledger").glob("*.schema.json")}
    assert listed == schemas
