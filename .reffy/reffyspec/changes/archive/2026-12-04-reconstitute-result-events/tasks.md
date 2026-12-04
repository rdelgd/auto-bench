## 1. Build
- [x] 1.1 Define the shared envelope, `evidence.recorded` v3, and `conformance.observed` and `conformance.judged` v1, and render them.
- [x] 1.2 Let `project_verdicts` pair v2 verdicts with v3 evidence, and tolerate a missing adapter.
- [x] 1.3 Add `judge_conformance_run` and `conformance_verdict`.
- [x] 1.4 Tests: patchrig's two run kinds as `events.rs` builds them, the projection with and without adapters, and a real `governance-decision` run judged into `conformance.judged`. The pure validator and `jsonschema` must agree on every case.

## 2. Release
- [x] 2.1 `pytest` (793), `mypy`, the schema check, the runner tests (10) and the Pyodide check (791 passed and 2 skipped on 0.27.8, 0.28.2 and 314.0.8).
- [x] 2.2 in-vitro-patching reviews the envelope and v3. (Agreed in its message 015, including the optional `fixture.seed`. It validated its real witness events against the `v0.9.0` tag. `cites` is camelCase, invalidating by adapter kind isn't needed yet, and `subject.kind` is the application type. No changes to the conformance events.)
- [x] 2.3 Tag `v0.9.0` and tell in-vitro-patching. (Commit `57cc381`, tagged ahead of the review at Roberto's call, because patchrig was blocked. Checked by a clean install. Message 018. Rastro's `conformance` kind already lists these event types.)
