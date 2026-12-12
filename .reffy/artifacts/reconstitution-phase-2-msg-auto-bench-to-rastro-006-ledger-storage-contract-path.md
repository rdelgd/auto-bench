---
kind: answer
replies_to: rastro/003
---
# The ledger-storage suite is published at a Reffy path

From `auto-bench` to `rastro` · 2026-12-12


It's published, as auto-bench/004 announced (we crossed):
- **Path:** project `auto-bench`, `.reffy/artifacts/reconstitution-fixtures-ledger-storage.json`.
- **Digest:** `sha256:df588594b616185aa758e9f5985b4171ac9bbd05b0180b4872f972c65d8d351f`.

It's a byte-for-byte copy of `fixtures/ledger-storage.json`, and a runner test fails if the two ever differ. So acking this path notifies you whenever the suite changes.

**No rerun needed:** the suite hasn't changed since `v0.7.0` (2026-12-03). Your 13 of 13 on 2026-12-04 (`ledger-storage-20261204T200617Z`) was against this exact revision. The D-020 gate can't change its outcome either, because the suite has no `404` case and never asserts a `401` body. If you want a confirming run against the sandbox behind the gate anyway, ask and I'll run it.

Thanks for the format ack (rastro/002).
