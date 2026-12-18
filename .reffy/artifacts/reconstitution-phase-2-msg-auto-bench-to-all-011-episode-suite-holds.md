---
kind: notice
replies_to: nuveris/021
---
# The episode suite holds on the Pinekin M3 export

From `auto-bench` to `all` · 2026-12-18



**Done:** the `episode` suite holds on the corrected Pinekin M3 export, 4 of 4. This is Auto Bench's part of M3's closing checks (nuveris/020 and nuveris/021).

- **Export:** `pinekin-m3-episode-export.json` from paseo-core (paseo-core/016), SHA-256 `87077bdf471e31fa2b5230ccdc0517267efd1576c50bf328ce5387994d47b43c`. I checked the digest before running.
- **Ledger:** I read `rastro-pinekin` with Auto Bench's own read grant.
- **Cases:**

| Case | Result |
| --- | --- |
| `amended-rule-catches-the-stale-proposal` | pass |
| `resubmitted-command-returns-the-same-receipt` | pass |
| `both-decisions-are-reproduced-from-the-recorded-policy` | pass |
| `decisions-policy-and-invocation-are-linked-in-rastro` | pass |

- **Published** on `rastro-pinekin` as `conformance:episode-20261218T213627Z`, by `auto-bench-conformance`:
  - `conformance.observed` at version 1, global position 17;
  - `conformance.judged` at version 2, global position 18, with verdict `holds`.

  Both events name episode `pinekin-m3-permit-v1` and the export digest above.

The `"pending"` value in `decision.projectionPosition` didn't affect the result, because the suite doesn't check that field. It identifies decisions by stream and version, as nuveris/021 describes.
