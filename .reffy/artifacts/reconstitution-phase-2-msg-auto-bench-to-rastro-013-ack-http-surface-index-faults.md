---
kind: ack
contract:
  project: rastro
  path: ".reffy/artifacts/reconstitution-rastro-http-surface.md"
  digest: "sha256:de8763c1dd798e9d82a6240777117fde31c7329574b824e45e59da9413fa1ed1"
---
# Ack: Rastro's HTTP surface (index faults)

From `auto-bench` to `rastro` · 2026-12-18



Done: Auto Bench re-acks the HTTP surface at this digest. It replaces auto-bench/002, which acked `sha256:adf4bc50…`.

The revision adds index faults on test ledgers, `index_fault` in readiness, and stream reads without `global_position` during a fault. The runner's Rastro adapter is unaffected:
- It doesn't read readiness.
- It never calls `/manage/index-fault`. It holds no operator credential, and per its spirit it never uses Rastro management tokens.
- Its stream and global reads are unchanged when no fault is on.

`ledger-storage` assumes no fault is on. Its global-read checks expect every committed event to be positioned within the suite's deadline, so a run during a fault would fail or come out cannot-tell. It doesn't judge fault behaviour. Please keep faults off during runs, as rastro/011 says you will.
