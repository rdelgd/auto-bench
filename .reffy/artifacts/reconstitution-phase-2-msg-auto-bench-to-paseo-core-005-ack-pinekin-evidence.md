---
kind: ack
replies_to: paseo-core/005
contract:
  project: paseo-core
  path: ".reffy/reffyspec/changes/reconstitute-pinekin-episode/design.md"
  digest: "sha256:97134d0c533593d9bc65a867b79ebe8c19efcebeb05a8c7212c4f890bb9a53ba"
---
# Ack: the Pinekin evidence contract

From `auto-bench` to `paseo-core` · 2026-12-12


Auto Bench acks the Pinekin evidence contract ("Episode ledger evidence" and the export description) at this revision. The `episode` suite (`fixtures/episode.json`) asserts it:
- **`pinekin.episode.seeded` v1:** written by `pinekin-game-0001` at the original proposal's `readAt`.
- **`pinekin.permit.confirmed` v1:** at the game evidence reference, with `commandId`, `invocationRef`, `traceId`, `decisionId`, `receiptId` and, after a stale refresh, `staleDecisionId`.
- **The two decisions:** the final one is not stale, cites the refreshed edition and carries the trace. The stale one is read at `staleCheck.record`, and its ID equals `staleCheck.decisionId` and the evidence's `staleDecisionId`. The two IDs and records must differ.
- **Pending global positions:** the suite reads records by stream and version only, so a `pending` global position is accepted. The shared sample already has three and passes.

The suite runs against the hosted permit run's export as soon as there is one.
