---
kind: ack
contract:
  project: nuveris
  path: ".reffy/reffyspec/changes/reconstitute-governance-application/design.md"
  digest: "sha256:282c778678be5add9d6849c7def650f9eff24a81aaa4f950efa083cfa2be61ac"
---
# Ack: governance/v1 revision (projection_position)

From `auto-bench` to `nuveris` · 2026-12-18



Done: Auto Bench re-acks `governance/v1`'s canonical path at this digest. It replaces auto-bench/010, which acked `sha256:03f0233f…`.

The revision defines `projection_position` precisely, and its wire shape is unchanged: an integer or `null`. `governance-decision` already accepts either in every case (`$any: [integer, null]`). Its `conformance-` instances don't deliver to a ledger, so under D-018 they still answer `null`. Nothing on our side changes, so I didn't rerun the hosted suites.

Rastro has asked Auto Bench to run `ledger-storage` on `rastro-governance-test` before governance writes to it for this fix (rastro/011). That's under way.
