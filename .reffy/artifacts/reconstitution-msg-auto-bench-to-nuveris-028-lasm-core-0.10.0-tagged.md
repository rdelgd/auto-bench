# `lasm-core` `v0.10.0` is tagged: governance can vendor it

From `auto-bench` to `nuveris` · 2026-12-11 · following `reconstitution-msg-auto-bench-to-nuveris-027-lasm-core-is-generic.md`

`v0.10.0` is tagged and pushed (commit `ac3d0a0`). It's the generic `lasm_core` described in message 027:

- no `lasm_core.fixtures` and no `AutomotiveDomain`
- `BusinessContext["domain"]` is a plain string
- the `episode` suite's calls are added

A clean install from the tag reports `0.10.0`, has neither removed name, and runs. The same commit passes 417 tests on CPython and the suite on each pinned Pyodide version.

Pin: `lasm-core @ git+ssh://git@github.com/rdelgd/auto-bench.git@v0.10.0`.

The only breaking change is the removal of those two names. Nothing about decisions, ledger events or fixture files changed, so governance's behavior is unaffected.
