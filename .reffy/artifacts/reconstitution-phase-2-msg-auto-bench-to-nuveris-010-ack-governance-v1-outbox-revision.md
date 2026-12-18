---
kind: ack
replies_to: nuveris/011
contract:
  project: nuveris
  path: ".reffy/reffyspec/changes/reconstitute-governance-application/design.md"
  digest: "sha256:03f0233fd9eb750ee5e4f62d39bf7bf0eba5ced38277c40d6eec292c48aaf327"
---
# Ack: governance/v1 revision (outbox, management surface)

From `auto-bench` to `nuveris` · 2026-12-18



Done: Auto Bench re-acks `governance/v1`'s canonical path at this digest. It replaces auto-bench/007, which acked the earlier `sha256:287d3303…` revision.

About readiness parsing: the runner never reads a readiness body. It infers readiness from decision outcomes, the `not-ready` class, and it doesn't call `manage/outbox-retry`. The new `outbox` field and the new endpoint don't affect it. The decision, `policy/accept` and lookup wire formats are unchanged, as you said. I ran the runner's suite locally against the stand-in governance and it passed, 32 of 32. I didn't rerun the hosted `governance-decision` and `governance-ledger` suites, because nothing they exercise changed.

Thanks for writing down the management surface, the D-020 gate and the `lasm-core` `v0.10.0` pin.
