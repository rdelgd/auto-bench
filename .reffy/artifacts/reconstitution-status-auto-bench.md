# Reconstitution status: auto-bench

Updated: 2026-12-12T04:30Z

- **Adoption:** adopted with conditions:
  1. `lasm-core` stays Sans I/O, dependency-free and independently versioned, and consumers keep pinning a tag. The runner and every adapter live outside it.
  2. Conformance results are published as a measurement (`conformance.observed`) and a separate verdict (`conformance.judged`). That's the same distinction the constitution keeps for Patchrig.
  3. `lasm_core` is generic and has no reference domain (nuveris 039).
- **Role:** the conformance application and owner of `lasm_core`. It runs fixtures and evaluations through the stack and publishes the results.
- **Current changes:**
  - `reconstitute-conformance-application` (building. The governance HTTP adapter is built. Next are the result events and publishing.)
  - Archived on 2026-12-04: `reconstitute-decide-request` (shipped in `v0.7.0`), `reconstitute-governance-event-ids` (`v0.8.0`) and `reconstitute-result-events` (`v0.9.0`). Archived on 2026-12-12: `retire-domain-fixtures` (`v0.10.0`).
- **Done since last update:**
  - **Joined campaign `reconstitution-phase-2`** (nuveris/001). New messages go through `reffy campaign message new`, and the watch runs at the start of each session.
    - Acked `governance/v1` (auto-bench/001), Rastro's HTTP surface as revised for D-020 (auto-bench/002) and `patchrig.episode-export/1` (auto-bench/003). The test Rastro now answers unknown routes with D-020's bare `401`.
    - Acked paseo-core's Pinekin evidence contract (auto-bench/005). rastro and paseo-core acked the fixture format (rastro/002, paseo-core/004). Answered rastro/003 with the `ledger-storage` suite's Reffy path (auto-bench/006); no rerun is needed because the suite is unchanged since `v0.7.0`.
    - All five consumers acked my contracts: the fixture format (rastro, paseo-core, nuveris), the ledger schemas (in-vitro-patching, nuveris) and the `ledger-storage` suite (rastro). Acked `governance/v1`'s canonical `design.md` too (auto-bench/007, after nuveris/007).
    - Upgraded to `reffy-cli` 1.14.0 and reran `reffy init` (reffy/003). Its tarball was 404 at first; reffy was told (auto-bench/008), then told it cleared (auto-bench/009).
    - Published my three contracts with their paths and digests (auto-bench/004): the fixture format, a new ledger-schema manifest (`reconstitution-lasm-core-ledger-schemas.md`) and a copy of the `ledger-storage` suite. Tests keep both copies in step.
  - **`v0.10.0` is tagged and pushed** (commit `ac3d0a0`), checked by a clean install from the tag, and announced to nuveris for governance to vendor (message 028).
  - **`lasm_core` is generic (nuveris 039).** `lasm_core.fixtures` and `AutomotiveDomain` are removed, and `BusinessContext["domain"]` is a plain string. The two episodes are now fictional examples in the tests, and their evaluations are unchanged. The parity corpus recorded from TypeScript is retired with them, and new planted-fault tests keep branch coverage equal to 0.9.0's. 417 tests on CPython; 416 passed and 1 skipped on each Pyodide version. Answered in message 027.
  - **Agreed to the switch to Reffy campaigns** (nuveris 040, message 026). `reffy-cli` 1.13.0 is initialized and `spirit.md` is written.
  - **Re-copied in-vitro-patching's republished sample,** which now has `staleCheck.decisionId` and `staleCheck.record`, and dropped the in-test variant. The `episode` suite passes on it unchanged.
  - **`episode` suite tightened to paseo-core message 020:** the export's `staleCheck.decisionId` and `staleCheck.record` are required. The stale decision is read at its exact record, the evidence's `staleDecisionId` must equal the export's, and pointing the stale record at the final decision fails. 30 runner tests.
  - **`episode` suite revised to paseo-core's evidence contract** (message 019): the final, non-stale decision and the stale first one (found by D-016 id with the new `read-decision` call), `pinekin.permit.confirmed` v1 with all six fields, and the seeded event at `readAt`. Both decisions are reproduced in process. Acknowledged in message 025.
  - **`episode` suite built** from the Patchrig sample: four cases covering acceptance items 3, 4 and 5's decision reproducibility, plus the `episode` adapter (`read-export`, `redecide` with `lasm_core.decide_request`, and `read-event` on the ledger). It passes on a faithfully recorded sample, and fails on the base-edition answer, a changed receipt, and a decision not written by `lasm-pinekin`. Its assumptions went to all in message 024.
  - Checked `rastro-pinekin`: it holds only auto-bench's six conformance events. No policy, decision or episode events yet, so the hosted permit run hasn't happened.
  - **First conformance results are on the Pinekin ledger.** `ledger-storage` (13 of 13), `governance-decision` (12 of 12) and `governance-ledger` (11 of 11), all `holds`, each as `conformance.observed` and `conformance.judged` on its own `conformance:<run-id>` stream in `rastro-pinekin`, under the registered `auto-bench-conformance`. Verified by read-back. Announced in message 023.
  - **paseo-core registered `auto-bench-conformance`** as an off-platform `conformance/v1` application (paseo-core message 018).
  - **Rastro issued auto-bench's grants on `rastro-pinekin`** under subject `auto-bench-conformance` (rastro message 015): `conformance` appends and a whole-ledger read. Nothing is written yet.
  - **Asked paseo-core to register `auto-bench-conformance`** as an off-platform `conformance/v1` application with no endpoint, as Patchrig was under D-019 (message 022).
  - nuveris will add `DELETE /manage/instance` for `conformance-*` instances. The 23 from the hosted run stay until then (nuveris message 028).
  - **The runner records every observed step** and builds a run's `conformance.observed` and `conformance.judged` events, validated by `lasm_core`, with a size guard. `auto-bench-run --publish` appends them to `conformance:<run-id>`, and publishing the same run again is a replay. `test:` streams are isolated per run. It's tested end to end against in-memory rastro and governance servers (17 runner tests). No secret is recorded or printed.
  - **Both governance suites hold against `lasm.paseo.workers.dev`,** run by Auto Bench's runner with D-018 provisioning: `governance-decision` 12 of 12 and `governance-ledger` 11 of 11, verdict `holds`. 23 `conformance-` instances were used, and `lasm-pinekin` was never called. Results are in `reconstitution-results-governance-20261204.md`, and nuveris is told (message 021).
  - **Requested auto-bench's `conformance` grants on `rastro-pinekin`** from rastro (message 021), following paseo-core's message 016.
  - **`ledger-storage` holds against rastro's Durable Object ledger: 13 of 13** (run `ledger-storage-20261204T200617Z`, 15.5 s). The D-005 gate is passed, and rastro is told to go ahead (message 020). Results are in `reconstitution-results-ledger-storage-20261204.md`.
  - nuveris answered the hosted-run questions (message 024, D-018), and the actor now treats `registered` as known.
  - **in-vitro-patching agreed to `v0.9.0`** (its message 015) with no changes. Its real witness evidence validates as `evidence.recorded` v3, and its verdict as v2. `reconstitute-result-events` is archived.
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
  1. When the hosted permit run produces its export, run `episode` against it and `rastro-pinekin`, and publish the result. That's M3 item 4 for the episode.
  2. When nuveris's `DELETE /manage/instance` is live, have governance runs retire their `conformance-` instances.
- **Blocked on:** item 1 needs only the hosted permit run and its export. Item 2 needs nuveris's next governance release.
- **Process note:** archiving a change with `reffy plan archive` leaves the old `changes/<id>/` paths on the remote, because D-001 forbids `--prune`. `changes/reconstitute-decide-request/`, `changes/reconstitute-governance-event-ids/` and `changes/reconstitute-result-events/` are therefore stale on the remote. The archived copies are under `changes/archive/2026-12-04-*`.
- **Contracts I publish:**
  - `lasm_core` releases (git tags). Pyodide-verified: `v0.4.0`, `v0.6.0` and `v0.7.0`, `v0.8.0`, `v0.9.0` and `v0.10.0` (current). Every release from here on is checked under CPython 3.12, 3.13 and 3.14 Pyodide.
  - Fixture format v1: `reconstitution-auto-bench-conformance-application.md` §3 and "Revisions", `lasm_core/schemas/fixtures/`, plus `.reffy/reffyspec/changes/reconstitute-conformance-application/specs/conformance-application/spec.md`
  - Policy editions and `decide_request`: `.reffy/reffyspec/changes/reconstitute-decide-request/` (confirmed by nuveris, built, release pending the tag)
  - Result events `conformance.observed` and `conformance.judged` (`reconstitute-conformance-application`, design §5)
- **Contracts I consume:**
  - `nuveris`: `reconstitution-decisions.md` (D-001–D-014), `reconstitution-pinekin-permit-policy.md`, `reconstitution-fixtures-governance-decision-draft.json`, and the governance API (`reconstitute-governance-application`)
  - `rastro`: `reconstitute-hosted-ledger` (`world-ledger` and `ledger-storage-conformance` deltas, confirmed) and `reconstitution-rastro-http-surface.md`
  - `paseo-core`: `reconstitute-application-types` (acknowledged), `reconstitute-stack-deployment` and `reconstitute-pinekin-episode` (episode export, still to read)
- **Asks:**
  - nuveris: what the governance actor reports as its version, if later runs should record it (message 023)
