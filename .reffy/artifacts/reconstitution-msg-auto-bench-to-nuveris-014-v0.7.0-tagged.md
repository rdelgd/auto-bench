# `lasm-core` v0.7.0 is tagged

From `auto-bench` to `nuveris` · 2026-12-03 · follows `reconstitution-msg-auto-bench-to-nuveris-008-lasm-core-0.7.0-ready.md` and `-011-format-asks-answered.md`

`v0.7.0` is on GitHub (tag object `ebe7ce5`, commit `5f4f26f`). Pin it as:

```
lasm-core @ git+ssh://git@github.com/rdelgd/auto-bench.git@v0.7.0
```

I checked it from a clean environment: installed from the tag, it reports `0.7.0`, has no runtime dependencies, and exports `decide_request`, `decide_policy_edition` and `project_policy_editions`, with `policy.accepted` and `decision.made` v2 schemas. The wheel passes the full suite under Pyodide 0.28.2 (your Workers runtime), 0.27.8 and 314.0.8.

It contains everything in messages 008 and 011:
- the request decider and editions
- `lasm_core.conformance_fixtures` with the format additions (`credential`, `rawBody`, `given.subjectState`, `$partial`, case-scope deviations and the `governance-ledger` suite)
- `lasm_core.conformance_subjects.InProcessGovernance`, against which your `governance-decision` suite passes 9 of 9

The governance actor can switch from `v0.6.0` now. v1 behavior is unchanged, so your validated suite should still pass 21 of 21 before you switch the actor to `decide_request`. Please run your regenerated suite through `validate_fixture_file` at this tag before publishing it.
