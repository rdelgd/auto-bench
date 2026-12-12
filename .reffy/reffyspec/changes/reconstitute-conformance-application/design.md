## Context
Auto Bench is the conformance application in the reconstitution
workplan (`nuveris-v1 / nuveris`). The full reasoning is in
`reconstitution-auto-bench-conformance-application.md`. This file
records the decisions the implementation depends on.

## Goals / Non-Goals
- Goals:
  - Keep every `lasm_core` release verified under Pyodide.
  - Publish one fixture format that the governance, ledger and episode
    suites share, independent of Django and storage.
  - Judge fixture results in pure code that also runs under Pyodide.
  - Publish conformance results to Rastro as a separate measurement and
    verdict.
- Non-Goals:
  - Domain fixtures. `lasm_core` is generic; `retire-domain-fixtures`
    removes them (nuveris 039).
  - Owning the decision contract. That's nuveris's.

## Decisions
- **Pyodide check, not a Pyodide skip.** The two Sans I/O tests that
  start a child interpreter get in-process variants. They clear
  `lasm_core` from `sys.modules`, re-import it and inspect what was
  loaded. Under CPython, the subprocess variants also keep running.
  Under Emscripten, only the in-process ones run. They record every
  absolute import statement during a fresh import, so they catch a
  third-party import even when the runner has already loaded that module.
  The check script pins one Pyodide release per CPython line (3.12, 3.13
  and 3.14) and runs each in its own Node process, because two Pyodide
  versions can't load in one process. Which line Cloudflare Workers
  ships is still to be confirmed. The pin moves with it.
  - Rationale: a skip would let a third-party import slip through
    exactly where it matters.
- **Node is a check-time tool only.** `scripts/pyodide_check.mjs` runs with
  `node`. Neither the library nor normal development requires Node.
- **The fixture format extends the parity corpus's case shape** (`id`,
  `description`, inputs, expected values, provenance, separate reviewed
  deviations). Expected values are never regenerated from a subject
  under test.
- **Calls and outcomes are abstract.** Fixtures name calls from a
  per-suite vocabulary and outcome classes. Subject adapters own the
  mapping to transports and status codes.
- **Concurrency is checked by invariants over seeded schedules.**
  Seeds are inputs to the pure driver and are recorded with results.
- **The driver is a step machine.** It gives out the next call, takes an
  observation and finally returns a case result. It never performs I/O.
- **The runner is a separate distribution** (`runner/`,
  `auto-bench-runner`) so `lasm-core` keeps zero dependencies.
- **Results are two event types** on stream kind `conformance`:
  `conformance.observed` (measurement) and `conformance.judged`
  (verdict). The verdict cites the observations it judged.

## Risks / Trade-offs
- `world-ledger` deltas from D-005 (`global_position` after the
  acknowledgement, `event_id` uniqueness scoped to the stream) change
  what `ledger-storage` asserts. The suite is written against Rastro's
  published deltas, so its expected values follow the deltas.
- Cloudflare's Pyodide may lag or lead the pinned version. The pin is
  one constant, and the check reports the versions it ran.

## Reffy Inputs
- reconstitution-auto-bench-conformance-application.md

## Open Questions
- Does nuveris want `decide_request` in `lasm_core`? (Sent as
  `reconstitution-msg-auto-bench-to-nuveris-001`.)
- What does paseo-core's conformance application type give the runner:
  a managed remote worker, or a Worker it hosts?
- Can a test application call `decide` without it counting as a real
  decision? Fixtures need a sandboxed governance instance or a test
  binding.
