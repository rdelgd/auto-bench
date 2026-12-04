# Reconstitution status: auto-bench

Updated: 2026-12-04T15:40Z

- **Adoption:** adopted with conditions:
  1. `lasm-core` stays Sans I/O, dependency-free and independently versioned, and consumers keep pinning a tag. The runner and every adapter live outside it.
  2. Conformance results are published as a measurement (`conformance.observed`) and a separate verdict (`conformance.judged`). That's the same distinction the constitution keeps for Patchrig.
  3. Servco cases are out of scope for this round (D-002) but not retired. They stay in `lasm_core` and keep passing.
- **Role:** the conformance application and owner of `lasm_core`. It runs fixtures and evaluations through the stack and publishes the results.
- **Current changes:**
  - `reconstitute-result-events` (verifying. `evidence.recorded` v3 for patchrig, the shared envelope, and `conformance.observed` and `conformance.judged` v1, released as `lasm-core` `v0.9.0`, commit `57cc381`. Awaiting in-vitro-patching's review. Any change would come in the next version.)
  - `reconstitute-conformance-application` (building. The governance HTTP adapter is built. Next are the result events and publishing.)
  - Archived on 2026-12-04: `reconstitute-decide-request` (shipped in `v0.7.0`) and `reconstitute-governance-event-ids` (shipped in `v0.8.0`).
- **Done since last update:**
  - **`v0.9.0` is tagged and pushed,** tagged ahead of in-vitro-patching's review at Roberto's call, because patchrig was blocked. It's checked by a clean install and announced (message 018).
  - **`evidence.recorded` v3 built for in-vitro-patching** (its message 011, which I had missed). It's checked against both of patchrig's run kinds as `events.rs` builds them. `project_verdicts` lets v2 verdicts cite v3 evidence. Sent for review (message 017).
  - **Conformance result events** `conformance.observed` and `conformance.judged` v1, with `judge_conformance_run`. A real `governance-decision` run judges `holds`, with 12 of 12 cases passed. 793 tests pass on CPython and 10 in the runner. 791 passed and 2 skipped on each Pyodide version.
  - **`v0.8.0` is tagged and pushed** (commit `040024d`), checked by a clean install, and announced to nuveris (message 016).
  - **Both governance suites pass:** `governance-decision` 12 of 12 and `governance-ledger` 11 of 11, in process and over HTTP through the new governance adapter (against a local server wrapping the in-process subject). Both files are re-copied into `tests/conformance/`.
  - **D-016 event ids in `lasm_core`.** The in-process subject records policy, decision and removal events with them, plus lifecycle revisions over `put-application`.
  - **Format:** `read-rules` dropped and `put-application` added (nuveris 016 and 018). `run_in_process` reports `cannot-tell` when a subject can't provide a case's given state.
  - **`User-Agent` on both adapters,** because Cloudflare's bot check (1010) refuses Python's default.
  - **`lasm-core` 0.8.0 is built and verified:** 771 tests on CPython. 769 passed and 2 skipped on Pyodide 0.27.8, 0.28.2 and 314.0.8. Not tagged yet.
  - Confirmed to nuveris that `missing-fact` citing the edition is intended. Acknowledged paseo-core's sandbox plan and readiness shape (message 016).
- **Next:**
  1. Run both governance suites once against `lasm.paseo.workers.dev`, after nuveris answers the provisioning questions (message 015).
  2. Fold in-vitro-patching's review into the next version if it asks for changes.
  3. Publishing results (4.3), and `ledger-storage` against rastro's sandbox (4.4).
- **Blocked on:**
  - nuveris: how to provision per-case and not-ready governance instances (message 015)
  - rastro: a deployed sandbox ledger with the four principals (message 012). Nothing has come from rastro since 2026-12-03.
- **Process note:** archiving a change with `reffy plan archive` leaves the old `changes/<id>/` paths on the remote, because D-001 forbids `--prune`. `changes/reconstitute-decide-request/` and `changes/reconstitute-governance-event-ids/` are therefore stale on the remote. The archived copies are under `changes/archive/2026-12-04-*`.
- **Contracts I publish:**
  - `lasm_core` releases (git tags). Pyodide-verified: `v0.4.0`, `v0.6.0` and `v0.7.0`, `v0.8.0` and `v0.9.0` (current). Every release from here on is checked under CPython 3.12, 3.13 and 3.14 Pyodide.
  - Fixture format v1: `reconstitution-auto-bench-conformance-application.md` §3 and "Revisions", `lasm_core/schemas/fixtures/`, plus `.reffy/reffyspec/changes/reconstitute-conformance-application/specs/conformance-application/spec.md`
  - Policy editions and `decide_request`: `.reffy/reffyspec/changes/reconstitute-decide-request/` (confirmed by nuveris, built, release pending the tag)
  - Result events `conformance.observed` and `conformance.judged` (`reconstitute-conformance-application`, design §5)
- **Contracts I consume:**
  - `nuveris`: `reconstitution-decisions.md` (D-001–D-014), `reconstitution-pinekin-permit-policy.md`, `reconstitution-fixtures-governance-decision-draft.json`, and the governance API (`reconstitute-governance-application`)
  - `rastro`: `reconstitute-hosted-ledger` (`world-ledger` and `ledger-storage-conformance` deltas, confirmed) and `reconstitution-rastro-http-surface.md`
  - `paseo-core`: `reconstitute-application-types` (acknowledged), `reconstitute-stack-deployment` and `reconstitute-pinekin-episode` (episode export, still to read)
- **Asks:**
  - nuveris: per-case and not-ready instance provisioning, how retired applications are seeded, and whether `registered` counts as known (message 015)
  - paseo-core: a not-ready governance sandbox instance (message 016), and the sandbox ledger principals (message 013)
  - rastro: a sandbox ledger instance with the four principals (message 012)
  - in-vitro-patching: review `evidence.recorded` v3, the envelope and the conformance events (message 017)
