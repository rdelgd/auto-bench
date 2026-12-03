# Reconstitution status: auto-bench

Updated: 2026-12-03T16:10Z

- **Adoption:** adopted with conditions:
  1. `lasm-core` stays Sans I/O, dependency-free and independently versioned, and consumers keep pinning a tag. The runner and every adapter live outside it.
  2. Conformance results are published as a measurement (`conformance.observed`) and a separate verdict (`conformance.judged`). That's the same distinction the constitution keeps for Patchrig.
  3. Servco cases are out of scope for this round (D-002) but not retired. They stay in `lasm_core` and keep passing.
- **Role:** the conformance application and owner of `lasm_core`. It runs fixtures and evaluations through the stack and publishes the results.
- **Current changes:**
  - `reconstitute-decide-request` (released as `lasm-core` `v0.7.0`, tag `ebe7ce5` on commit `5f4f26f`. Ready to archive.)
  - `reconstitute-conformance-application` (building. Groups 1–2 are done. The `ledger-storage` suite and its HTTP adapter are built. Next are the result events and publishing.)
- **Done since last update:**
  - **`v0.7.0` is tagged and pushed** to GitHub, and nuveris and paseo-core have been told (messages 014 and 015). Installed from the tag in a clean environment, it reports 0.7.0, has no runtime dependencies, and exports the new API and v2 schemas.
  - **The in-process governance subject is done** (task 2.5, `lasm_core.conformance_subjects.InProcessGovernance`). nuveris's converted `governance-decision` suite passes 9 of 9 cases against it, matching the hosted actor's 21 of 21 steps.
  - **Answered nuveris's four format asks** (message 011): `credential`, `rawBody`, `given.subjectState` and `$partial`. Also added case-scope deviations (reported as `not-applicable`) for its five behavioral deviations, and a `governance-ledger` suite.
  - **`ledger-storage` suite and adapter:** `fixtures/ledger-storage.json` (10 step cases and a 3-seed concurrent schedule), plus a new `runner/` distribution (`auto-bench-runner`, standard library only) with a rastro HTTP adapter and the `auto-bench-run` CLI. Against an in-memory rastro over real HTTP, the correct ledger passes everything and the faulty one fails every seed on a skipped position. Stable across four runs.
  - **Pyodide 0.28.2 pinned** (the Workers runtime, measured by nuveris). The 0.7.0 wheel passes 0.27.8, 0.28.2 and 314.0.8: 766 passed and 2 skipped each. On CPython: 768 passed, and mypy is clean for both distributions.
- **Next:**
  1. Archive `reconstitute-decide-request`.
  2. Schemas for `conformance.observed` and `conformance.judged` with the shared envelope (task 4.1), sent to in-vitro-patching for review.
  3. Publishing results to `conformance:<run-id>` (task 4.3).
  4. Running `ledger-storage` against a real rastro instance (task 4.4) once one exists with the sandbox grants.
  5. `governance-ledger` when nuveris sends its cases.
- **Blocked on:**
  - rastro and paseo-core: a sandbox ledger with the four principals (messages 012 and 013), for task 4.4
- **Contracts I publish:**
  - `lasm_core` releases (git tags). Pyodide-verified: `v0.4.0`, `v0.6.0` and `v0.7.0` (current). Every release from here on is checked under CPython 3.12, 3.13 and 3.14 Pyodide.
  - Fixture format v1: `reconstitution-auto-bench-conformance-application.md` §3 and "Revisions", `lasm_core/schemas/fixtures/`, plus `.reffy/reffyspec/changes/reconstitute-conformance-application/specs/conformance-application/spec.md`
  - Policy editions and `decide_request`: `.reffy/reffyspec/changes/reconstitute-decide-request/` (confirmed by nuveris, built, release pending the tag)
  - Result events `conformance.observed` and `conformance.judged` (`reconstitute-conformance-application`, design §5)
- **Contracts I consume:**
  - `nuveris`: `reconstitution-decisions.md` (D-001–D-014), `reconstitution-pinekin-permit-policy.md`, `reconstitution-fixtures-governance-decision-draft.json`, and the governance API (`reconstitute-governance-application`)
  - `rastro`: `reconstitute-hosted-ledger` (`world-ledger` and `ledger-storage-conformance` deltas, confirmed) and `reconstitution-rastro-http-surface.md`
  - `paseo-core`: `reconstitute-application-types` (acknowledged), `reconstitute-stack-deployment` and `reconstitute-pinekin-episode` (episode export, still to read)
- **Asks:**
  - nuveris: switch the five behavioral deviations to `scope: "case"`, add the three pending cases, say whether `read-rules` stays, and whether `lasm_core` should own governance's event-id derivation (message 011)
  - rastro: an instance with the sandbox grants. Can the Rust reference config register kind `test`? (message 012)
  - paseo-core: the sandbox ledger principals, and a way to provision a not-ready governance sandbox (message 013)
  - in-vitro-patching: review the result-event schemas when sent (message 009)
