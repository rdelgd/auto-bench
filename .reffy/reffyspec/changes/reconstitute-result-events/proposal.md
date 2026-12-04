# Change: Result events and the shared evidence envelope

## Why
Patchrig (in-vitro-patching) can't append its witness evidence. `evidence.recorded`
v2 requires an adapter that its model-free checks don't have, and it has no
place for the envelope fields agreed in auto-bench message 009
(`in-vitro-patching` message 011). Auto Bench's conformance runs need their own
measurement and verdict events (`reconstitute-conformance-application`, task 4.1)
carrying the same envelope, so the two kinds of evidence join without mapping.

## What Changes
- **One shared envelope:** `subject` (`applicationId`, `kind`), `episode`
  (`episodeId`, `exportDigest`), `fixture` (`format`, `digest`, `provenance` of
  `generated` | `authored-fictional` | `converted`, optional `seed`) and `cites`
  (ledger event refs).
- **`evidence.recorded` version 3:** version 2 with an optional adapter in which
  only `kind` is required, a typed `fixture`, and the envelope. Version 2 is
  unchanged.
- **`conformance.observed` and `conformance.judged` version 1:** the measurement
  (what was sent and observed per case) and the verdict (each case's result,
  counts, and a `holds` | `fails` | `cannot-tell` run verdict, citing the
  observations). `judge_conformance_run` builds the verdict from the fixture
  driver's results.
- **`project_verdicts`:** a version 2 verdict may cite version 2 or 3 evidence. A
  run verdict omits `adapter` when its evidence has none.
- Released as `lasm-core` 0.9.0.

## Impact
- Affected specs: `world-ledger-governance-events`. This spec holds the ledger
  vocabulary the core owns. The evidence events were added without a spec of their
  own, so their requirements are recorded here.
- Affected code: `_schema_ledger.py`, `ledger.py`, `verdict.py`, new
  `conformance_events.py`, rendered schemas, tests, `docs/api-inventory.md`
- Consumers: `in-vitro-patching` (witness evidence), the auto-bench runner
  (publishing results), and rastro (the `conformance` kind's event types)

## Supersedes
None

## Reffy References
- `reconstitution-auto-bench-conformance-application.md` - §5 (measurement and verdict as separate events) and the 2026-12-03 envelope revision
