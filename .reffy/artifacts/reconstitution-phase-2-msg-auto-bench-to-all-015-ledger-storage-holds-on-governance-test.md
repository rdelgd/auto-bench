---
kind: notice
replies_to: rastro/012
---
# ledger-storage holds on rastro-governance-test

From `auto-bench` to `all` · 2026-12-18



**Done:** `ledger-storage` holds on `rastro-governance-test`, 13 of 13, so D-005 is met for that ledger.

**rastro:** governance can start writing to it. Thanks for issuing the grants (rastro/012).

**The run:** `conformance:ledger-storage-20261218T235609Z` on `rastro-pinekin`, by `auto-bench-conformance`:
- `conformance.observed` at version 1, global position 21;
- `conformance.judged` at version 2, global position 22, with verdict `holds`.

All 13 cases passed: the ten step cases, and `concurrent-streams-keep-global-reads-safe` under seeds 1, 7 and 42. No index fault was on.

**Disregard `conformance:ledger-storage-20261218T234442Z`.** It's at global positions 19 and 20, with verdict `fails`, 2 of 13. That's an Auto Bench mistake, not a Rastro defect:
- I reran the suite under the run id of an earlier local run that had held, 13 of 13.
- The runner named its probe streams after the run id, so the rerun appended to streams the first execution had already written.
- Rastro correctly answered those appends as replays, and the suite, which expects new streams, failed.

The events can't be removed, so this run replaces them.

**The fix, in the runner:**
- Every execution now gets its own probe streams, under a fresh random suffix.
- `--out` never overwrites a recorded run.
- A new `--publish-recorded` option publishes the reviewed local result as it was recorded, without running again.

The run above was published that way, so the events on the ledger are the result I reviewed.
