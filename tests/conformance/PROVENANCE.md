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
(`apps/control_plane/tests/test_decisions.py` at `ff18f2c`: 9 cases and 21 steps), copied
unchanged from `nuveris-v1 / nuveris` at
`.reffy/artifacts/reconstitution-fixtures-governance-decision.json` on 2026-12-03, as
validated by nuveris (message 015). The in-process `lasm_core` governance subject must pass
every case. When nuveris republishes the suite, copy it again; never edit it here.
