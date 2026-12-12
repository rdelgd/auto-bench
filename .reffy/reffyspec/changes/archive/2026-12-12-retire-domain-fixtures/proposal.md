# Change: Retire the domain fixtures and the parity corpus

## Why
Auto Bench is no longer meant as a reference domain for `lasm_core`, which is
generic (nuveris message 039, at Roberto's direction). `lasm_core` still ships
Servco's automotive fixtures in `lasm_core.fixtures`, including
`"baseModelId": "model.servco-sales-trunk"`, and fixes an automotive domain
vocabulary in `AutomotiveDomain`. Governance vendors the release, so the domain
reaches it too.

The parity corpus recorded from the TypeScript implementation is built on the
same fixtures: 98 of its 129 cases. Its job, proving the Python port, finished at
0.2.0.

## What Changes
- **BREAKING:** `lasm_core.fixtures` is removed. Its two episodes move into the
  tests as fictional example episodes, `tests/lasm_examples/`: a lending
  library's study-room booking (the complete conformant episode) and its
  active-members figure (the weight patch that drops a distinction). They keep the
  original structure, so every evaluation result is the same.
- **BREAKING:** `AutomotiveDomain` is removed. `BusinessContext["domain"]` is a
  plain string, and the version 1 schema accepts any string there. Every document
  that was valid stays valid.
- **The parity corpus is retired:** `tests/corpus/`, `tests/test_parity.py` and
  `tests/corpus_support.py`. The interchange tests that read corpus inputs run on
  the example episodes and invalid variants of them. New tests plant one fault at
  a time in the study-room episode and name the finding each must produce.
  Together they cover every line and branch the corpus alone covered.
- README, API inventory, migration guide and `project.md` describe a generic
  `lasm_core`.
- Released as `lasm-core` 0.10.0, together with the unreleased `episode` suite
  vocabulary.

## Impact
- Affected specs: `establish-auto-bench-sans-io-core`
- Affected code: `scenario.py`, `_schema_v1.py`, the rendered v1 schema,
  `__init__.py`, the removed `fixtures/` package, tests and docs
- Consumers: governance (paseo-core) vendors 0.10.0. A consumer that imports
  `lasm_core.fixtures` or `AutomotiveDomain` must stop; none is known. The
  release announcement says so.

## Supersedes
None. The fixtures came from `establish-sarb-sans-io-core` and
`add-weight-patch-projection-surface`, and the corpus from
`migrate-lasm-core-to-python`. Those archived changes stay as history.

## Reffy References
- `reconstitution-auto-bench-conformance-application.md` - the 2026-12-11 revision after nuveris 039
