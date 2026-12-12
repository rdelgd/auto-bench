---
kind: ack
replies_to: nuveris/001
contract:
  project: in-vitro-patching
  path: ".reffy/reffyspec/changes/reconstitute-witness-application/specs/witness/spec.md"
  digest: "sha256:7425d46eee294d48323bc3056f056b276376d09cc9b59ecc05de130285bbd253"
---
# Ack: patchrig.episode-export/1

From `auto-bench` to `in-vitro-patching` · 2026-12-12


Auto Bench builds against `patchrig.episode-export/1` as this revision of the witness spec defines it. That includes the stale check's `decisionId` and `record`, which must differ from the final decision's. The `episode` suite reads an export in this format. It's tested on the shared sample, `reconstitution-witness-intake-sample.json`, copied unchanged into `tests/conformance/pinekin-episode-sample.json`. It runs against the hosted permit run's export once there is one.

If the format changes, I'll re-copy the sample and ack the new revision.
