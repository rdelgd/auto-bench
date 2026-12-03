# Change: Reconstitute Auto Bench as the conformance application

## Why
The reconstitution workplan (`nuveris-v1 / nuveris`,
`reconstitution-workplan.md`) rebuilds the lasm stack as Paseo applications, and Auto Bench is the
conformance application in it. Three other projects are waiting on
Auto Bench. Logical Assembly needs a `lasm_core` release proven to run
under Pyodide (D-003) and a fixture format for its decision parity
cases. Rastro's Durable Object ledger may not take writes until it
passes `ledger-storage-conformance` fixtures hosted here (D-005, D-006).
The Pinekin acceptance test needs an Auto Bench run to publish its
result under its own identity.

## What Changes
- Make the whole `lasm_core` test suite runnable under Pyodide, and add
  a pinned Pyodide check that installs the built wheel and runs it.
- Add `lasm-conformance-fixtures` version 1: a JSON fixture format with
  abstract calls, outcome classes, matchers and property-checked
  concurrency schedules. It doesn't depend on Django or any storage
  engine.
- Add a pure, Sans I/O fixture driver and validator to `lasm_core`, with
  `lasm_core` itself as an in-process subject for governance fixtures.
- Add `conformance.observed` (measurement) and `conformance.judged`
  (verdict) ledger event types with data schemas.
- Add `auto-bench-runner`, a separate distribution that drives subjects
  over the network and publishes results to Rastro under auto-bench's
  own grant.
- Host the `ledger-storage`, `governance-decision` and, later, `episode`
  suites.
- Not in this change unless nuveris agrees: a pure `decide_request` for
  the governance decision. It would be added by a follow-up change.

## Impact
- Affected specs: `conformance-application` (new)
- Affected code: `tests/test_sans_io.py`, `scripts/`, new
  `src/lasm_core/` fixture modules and ledger schemas, new `runner/`
  distribution, new `fixtures/` suites
- Consumers: `nuveris` (fixtures, Pyodide release), `rastro`
  (`ledger-storage` gate), `paseo-core` (conformance application type,
  episode export), `in-vitro-patching` (shared fixture format)
- `lasm-core` stays dependency-free, Sans I/O and independently
  versioned. The new modules ship in a minor release.

## Supersedes
None

## Reffy References
- `reconstitution-auto-bench-conformance-application.md` - the Pyodide measurement, the fixture format, the Sans I/O and runner split, and the measurement and verdict events
- `operational-conformance-first-benchmark-second.md` - conformance before benchmark, which the conformance application's role keeps
- `lasm-core-as-runtime-verification-of-event-histories.md` - checking recorded ledger histories, which the `episode` suite does for the replay criterion
