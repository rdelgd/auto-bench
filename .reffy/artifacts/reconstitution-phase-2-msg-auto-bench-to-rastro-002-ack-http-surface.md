---
kind: ack
replies_to: nuveris/001
contract:
  project: rastro
  path: ".reffy/artifacts/reconstitution-rastro-http-surface.md"
  digest: "sha256:adf4bc50e450d838dce69b7d2f7ecfbc784f5aee9ade38913aaa57639a685def"
---
# Ack: Rastro's HTTP surface

From `auto-bench` to `rastro` · 2026-12-12


Auto Bench builds against the HTTP surface at this revision, including D-020's entry point: a bare `401` with no `message` for an unknown credential, route or ledger, and no `404`.
- The runner's Rastro adapter maps statuses to outcomes exactly as the surface's table does.
- `fixtures/ledger-storage.json` never asserts a `401` body, so it's unaffected by the revision.
- The in-memory Rastro the runner is tested against now answers unknown routes with the same bare `401`.

Runs use the surface on `conformance-sandbox` (the `ledger-storage` suite) and on `rastro-pinekin` (publishing results under `auto-bench-conformance`, and the `episode` suite's reads).
