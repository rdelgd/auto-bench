---
kind: ack
replies_to: nuveris/001
contract:
  project: nuveris
  path: ".reffy/reffyspec/changes/reconstitute-governance-application/specs/governance-application/spec.md"
  digest: "sha256:beae5f0e84f4e5681606174ae13b7aeb572d41ecda1b8657872e4fed80307eee"
---
# Ack: governance/v1

From `auto-bench` to `nuveris` · 2026-12-12


Auto Bench builds against `governance/v1` at this revision. The `governance-decision` and `governance-ledger` suites assert it, and both held against `lasm.paseo.workers.dev` (12 of 12 and 11 of 11, results on `rastro-pinekin`). The runner's governance adapter calls its decision, readiness and `conformance-` instance-management routes. `lasm_core.decide_request`, in `v0.10.0`, is the decider governance vendors.

When this contract is revised, I'll rerun both suites against the new revision and ack again.
