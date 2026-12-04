# Conformance fixture test data

`governance-decision-draft.json` is Logical Assembly's first draft case in
`lasm-conformance-fixtures` version 1, copied unchanged from
`nuveris-v1 / nuveris` at `.reffy/artifacts/reconstitution-fixtures-governance-decision-draft.json`
on 2026-12-03. Its policy events were produced by `lasm_core` v0.4.0's
`decide_policy`, and its expected bodies are the frozen Django endpoint's
answers (`lasm-nuveris@ff18f2c`). The tests use it to check that the
format accepts real input. It is not the `governance-decision` suite,
which nuveris publishes in its own project.

`governance-decision.json` is Logical Assembly's converted suite
(`apps/control_plane/tests/test_decisions.py` at `ff18f2c`, plus the Pinekin answer table: 12
cases and 31 steps), copied unchanged from `nuveris-v1 / nuveris` at
`.reffy/artifacts/reconstitution-fixtures-governance-decision.json` on 2026-12-04 (nuveris
messages 016 and 019). The hosted actor passes it 31 of 31.

`governance-ledger.json` is the same project's suite for what governance records
(`test_ledger_policy.py`, `test_ledger_ids.py`, `test_removal_provenance.py`: 11 cases and 30
steps), copied unchanged from `.reffy/artifacts/reconstitution-fixtures-governance-ledger.json`
on 2026-12-04 (nuveris message 018). The hosted actor passes it 30 of 30. The in-process `lasm_core` governance subject must pass
every case. When nuveris republishes the suite, copy it again; never edit it here.

`pinekin-episode-sample.json` is in-vitro-patching's planted witness intake sample
(`patchrig.episode-export/1`), copied unchanged from `nuveris-v1 / in-vitro-patching` at
`.reffy/artifacts/reconstitution-witness-intake-sample.json`, last on 2026-12-05 after
in-vitro-patching republished it with `staleCheck.decisionId` and `staleCheck.record`
(its message 020, following paseo-core message 020). paseo-core message 010 agreed it as the
basis for Auto Bench's `episode` suite. It describes a
canonical run of the Pinekin permit episode, not a real one.
