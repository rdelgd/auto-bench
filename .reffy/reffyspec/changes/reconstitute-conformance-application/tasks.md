## 1. lasm_core under Pyodide (no cross-project dependency)
- [x] 1.1 Measure `v0.4.0` and `v0.6.0` under Pyodide 0.27.7 (553/555 and 672/674 pass. The only failures are the two subprocess tests.)
- [x] 1.2 Add in-process variants of the two subprocess Sans I/O tests and select them under Emscripten.
- [x] 1.3 Add `scripts/pyodide_check.mjs` with pinned Pyodide versions (0.27.8, 0.29.5 and 314.0.8: CPython 3.12, 3.13 and 3.14), and document it in the README.
- [x] 1.4 Run the full suite under Pyodide with zero failures and record the result in the status page. (`v0.6.0` wheel plus the new tests: 674 passed and 2 skipped on each pinned version. The skips are the subprocess variants, whose in-process variants ran.)

## 2. Fixture format v1 (M1 contract)
- [x] 2.1 Write the `lasm-conformance-fixtures` v1 JSON Schema and render it under `schemas/fixtures/`.
- [x] 2.2 Add a pure validator for fixture files (`lasm_core.conformance_fixtures.validate_fixture_file`). It accepts nuveris's draft unchanged.
- [x] 2.3 Add the pure step-machine driver with matchers (`$any` with one kind or a list, `$bind`, `$ref`, `$absent`, `sameAs`), outcome classes and reviewed deviations as JSON Pointers.
- [x] 2.4 Add schedule cases and the invariants `per-stream-gapless`, `no-global-skip`, `global-complete` and `idempotent-retry`. Skips are judged from the reader's starting position, and the faulty-reference case fails as required.
- [x] 2.5 Add the in-process `lasm_core` governance subject (`accept-policy`, `decide`, `read-rules`), mapping the governance API's snake_case wire to `lasm_core` records and calling `decide_request`. (`lasm_core.conformance_subjects`. nuveris's suite passes 9 of 9 cases.)
- [ ] 2.6 Publish the format and get read confirmations from nuveris, rastro and in-vitro-patching.

## 3. Suites
- [x] 3.1 `ledger-storage`: convert Rastro's conformance fixtures. Add cross-shard concurrency cases and the faulty-store negative case. (`fixtures/ledger-storage.json`. The faulty case is in the runner tests.)
- [x] 3.2 Update `ledger-storage` for Rastro's published `world-ledger` deltas once confirmed. (No positions in acknowledgements, and the same id on two streams.)
- [x] 3.3 `governance-decision`: take in nuveris's converted Django cases. (`tests/conformance/governance-decision.json`. Three pending cases wait on nuveris regenerating with the new fields.)
- [ ] 3.4 `episode`: cases for workplan acceptance items 3–5 over paseo-core's episode export. (Built: `fixtures/episode.json` with four cases for items 3, 4 and 5's decision, the `episode` vocabulary, and `auto_bench_runner.episode`. Tested against the Patchrig sample and a seeded ledger. Revised to paseo-core's evidence contract, messages 019 and 020: two decision records, each read at its exact export reference (`decision.record` and `staleCheck.record`), the evidence's `staleDecisionId` equal to `staleCheck.decisionId`, `pinekin.permit.confirmed` v1, and the stale decision's D-016 id resolving to its record. Tests use the planted sample plus the two new fields until in-vitro-patching republishes it. Waits only on the hosted permit run's export.)

## 4. Results and runner
- [x] 4.1 Add `conformance.observed` and `conformance.judged` event data schemas to the ledger vocabulary, with in-vitro-patching's shared envelope fields `subject`, `episode`, `fixture` and `cites`. (Built in `reconstitute-result-events` with `evidence.recorded` v3, awaiting in-vitro-patching's review.)
- [x] 4.2 Create the `auto-bench-runner` distribution with HTTP subject adapters for the governance and ledger applications. (The distribution, the rastro adapter, the CLI, and the governance adapter with D-018 provisioning and the `conformance-` guard are done. Both governance suites hold against `lasm.paseo.workers.dev`: 12 of 12 and 11 of 11.)
- [x] 4.3 Publish run results to `conformance:<run-id>` under auto-bench's grant. (The first three runs, ledger-storage and both governance suites, all `holds`, are on `rastro-pinekin` under the registered `auto-bench-conformance`, verified by read-back. Message 023.)
- [x] 4.4 Run `ledger-storage` against the Rust reference and the Durable Object ledger (the D-005 gate). (The Durable Object ledger passes 13 of 13, run `ledger-storage-20261204T200617Z`. The Rust reference run was skipped at rastro's request, since the service is retired.)
- [x] 4.5 Record per-step observations in the runner and suffix `test:` streams per run, so a run can append `conformance.observed` before `conformance.judged`. (`auto_bench_runner.record`: recording, `isolate_streams`, `run_events` with a 1 MB size guard, and `publish`, which is idempotent. The CLI has `--out` and `--publish` for both suite families. All tested against in-memory rastro and governance servers.)

## 5. Verification
- [ ] 5.1 `uv run pytest`, `uv run mypy` and the Pyodide check pass.
- [ ] 5.2 `reffy plan validate reconstitute-conformance-application` passes.
- [ ] 5.3 Release `lasm-core` with the new modules and tell consumers.
