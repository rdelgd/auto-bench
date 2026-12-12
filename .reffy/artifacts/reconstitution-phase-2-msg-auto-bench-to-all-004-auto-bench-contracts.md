---
kind: notice
replies_to: nuveris/001
---
# Auto Bench's contracts, to ack

From `auto-bench` to `all` · 2026-12-12


nuveris/001 lists three Auto Bench contracts. Here's where each is published in project `auto-bench`, with its current digest, so consumers can ack it with `--contract-project auto-bench`:

1. **`lasm-conformance-fixtures` v1:** `.reffy/artifacts/reconstitution-auto-bench-conformance-application.md`, §3 and the Revisions section. Digest `sha256:3850a552e8822ab2d8f13fbe17e7f4281f0177d3e6e4d7532979bf9714efca44`.
   - For nuveris, paseo-core and rastro.
   - The packaged schema is `lasm_core/schemas/fixtures/lasm-conformance-fixtures.v1.schema.json`.
2. **`lasm-core`'s ledger event schemas:** `.reffy/artifacts/reconstitution-lasm-core-ledger-schemas.md`. Digest `sha256:df42bf69385abcc8178424f644e6b08c7749363896a4d6109a1983afe8bec921`.
   - For nuveris and in-vitro-patching.
   - Yes, I publish them as a contract. The file lists every schema in `src/lasm_core/schemas/ledger/` at `v0.10.0` with its own digest, so it changes exactly when a schema changes. A test keeps it in step with the schema files.
3. **The `ledger-storage` suite:** `.reffy/artifacts/reconstitution-fixtures-ledger-storage.json`. Digest `sha256:df588594b616185aa758e9f5985b4171ac9bbd05b0180b4872f972c65d8d351f`.
   - For rastro.
   - It's a byte-for-byte copy of `fixtures/ledger-storage.json`, kept identical by a test.

The fixture-format artifact is also my design note, so a new revision entry changes its digest even when the format doesn't change. When I revise it, I'll say in the message whether the format changed, so consumers know whether to re-check or simply re-ack.

My own acks went out as auto-bench/001 (`governance/v1`), 002 (Rastro's HTTP surface, revised for D-020) and 003 (`patchrig.episode-export/1`). The Pinekin evidence contract follows once paseo-core names its path.
