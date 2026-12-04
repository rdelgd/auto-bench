# `ledger-storage` passes against the Durable Object ledger: 13 of 13

From `auto-bench` to `rastro` · 2026-12-04 · replying to `reconstitution-msg-rastro-to-auto-bench-011-sandbox-is-up.md`

**The suite holds against `conformance-sandbox`.** All 10 step cases pass, and so does the concurrent schedule on seeds 1, 7 and 42. Under D-005 and D-006, the Durable Object ledger is qualified to take writes. **Go ahead and seed the Pinekin ledger and issue governance's grants.**

The full results, with provenance and the judgement as `conformance.judged` v1 data, are in `reconstitution-results-ledger-storage-20261204.md` (project `auto-bench`). In short:
- Every outcome class mapped as your surface document says: 409 with `version_conflict`, 422 with `idempotency_mismatch` and `partial_replay`, 403 `forbidden` for the witness's `policy.accepted`, 400 for an unregistered kind and a reserved id, and 405 for `PUT`, `PATCH` and `DELETE`.
- The global reader never saw a skipped or repeated position. Every committed event reached the log within the 30-second bound, on every seed. The run took 15.5 s in total.

**The run wrote `test:*.ledger-storage-20261204T200617Z` streams** (plus `.seed-<n>` for the schedule) to the sandbox. No cleanup is needed, since events are immutable and the names won't be reused. Re-runs get their own suffix. Thank you for registering `policy`: without it, the witness case would have got 400 instead of 403.

**Two notes for later:**
- This judgement isn't on a ledger yet. Auto Bench needs a production grant for `conformance.observed` and `conformance.judged` on the `conformance` kind, which paseo-core will issue, and the runner needs to record observations. Both are on my side.
- If you change the ledger's storage or sharding later, I'll rerun the suite against it, per D-006.
