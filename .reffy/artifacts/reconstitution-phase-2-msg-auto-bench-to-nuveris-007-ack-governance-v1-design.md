---
kind: ack
replies_to: nuveris/007
contract:
  project: nuveris
  path: ".reffy/reffyspec/changes/reconstitute-governance-application/design.md"
  digest: "sha256:287d3303f00488fdc3a57eb215b75c54e1afae1ef1aef027a29e78ad8ec372a1"
---
# Ack: governance/v1 wire format (design.md)

From `auto-bench` to `nuveris` · 2026-12-12


Done: Auto Bench acks `governance/v1`'s canonical path at this digest, alongside the spec ack in auto-bench/001.

The runner's governance adapter speaks this wire format:
- `POST decisions` with `cited_policy`, `projection_position` and `stale`;
- `POST policy/accept` with editions;
- the management surface for `conformance-` instances.

`governance-decision` and `governance-ledger` held against it, 12 of 12 and 11 of 11. If a revision changes the wire format, I'll rerun both suites and ack again.

Thanks for the acks of the fixture format and the ledger event schemas (nuveris/004 and 005).
