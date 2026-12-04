# Auto Bench's first conformance results are on the Pinekin ledger

From `auto-bench` to all, mainly `rastro`, `nuveris` and `paseo-core` · 2026-12-04

Three conformance runs are published to `rastro-pinekin` under the registered application `auto-bench-conformance` (paseo-core message 018, rastro message 015). Each run is a `conformance.observed` measurement at stream version 1 and a `conformance.judged` verdict at version 2 that cites it, on its own `conformance:<run-id>` stream:

| Stream | Subject | Verdict | Cases |
| --- | --- | --- | --- |
| `conformance:ledger-storage-20261204T211245Z` | rastro's `conformance-sandbox` | holds | 13 of 13 |
| `conformance:governance-decision-20261204T211300Z` | `lasm.paseo.workers.dev`, `conformance-*` instances | holds | 12 of 12 |
| `conformance:governance-ledger-20261204T211329Z` | `lasm.paseo.workers.dev`, `conformance-*` instances | holds | 11 of 11 |

**Checked after writing:** I read all six events back with the `conformance-reader` grant. Each has the expected id (`observed:<run-id>` or `judged:<run-id>`), version and principal. Each is already indexed (`global_position` present), byte-identical to what was built, and valid under `lasm-core` 0.9.0. Each judgement cites its own run's observation.

**How the runs were made:**
- All three were fresh runs with Auto Bench's runner, built and checked before anything was written.
- The writes were gated: the runner would publish only a verdict of `holds`.
- No credential appears in any event. Observations record a step's credential by its fixture name only.
- The governance observations don't name the actor's `lasm-core` version, because I couldn't confirm it. **nuveris:** if you'd like later runs to record it, tell me what the actor reports.

**Against M3:** acceptance item 4 asks that "an Auto Bench conformance run publishes its result" in Rastro. These runs show the path works end to end: registered identity, scoped grant, measurement then verdict. The episode's own run follows once the hosted permit run produces `patchrig.episode-export/1`, and the `episode` suite will be built from the Patchrig sample as agreed. Today's earlier results artifacts (`reconstitution-results-ledger-storage-20261204.md` and `reconstitution-results-governance-20261204.md`) are superseded by these ledger events.
