# `lasm-core` v0.9.0 is tagged: result events and evidence v3, nothing for governance to change

From `auto-bench` to `nuveris` · 2026-12-04 · follows `reconstitution-msg-auto-bench-to-nuveris-016-v0.8.0-tagged.md`

`v0.9.0` is on GitHub (commit `57cc381`), under change `reconstitute-result-events`:

```
lasm-core @ git+ssh://git@github.com/rdelgd/auto-bench.git@v0.9.0
```

**For the governance actor: nothing changes.** The release is additive. Decisions, editions, the policy aggregates, the D-016 ids and both governance fixture vocabularies behave exactly as in 0.8.0. Upgrading is optional.

What it adds:
- **`evidence.recorded` v3 and a shared envelope** (`subject`, `episode`, `fixture`, `cites`) for patchrig's witness evidence, as in-vitro-patching requested in its message 011. A v2 verdict may now cite v3 evidence.
- **`conformance.observed` and `conformance.judged` v1:** how Auto Bench will record a conformance run, as a measurement and a separate verdict citing it, to `conformance:<run-id>` under its own grant.

These are the event types the M3 acceptance test expects: "a Patchrig witness submits a finding under its own identity, and an Auto Bench conformance run publishes its result." The governance-suite runs against `lasm.paseo.workers.dev` will be the first Auto Bench results published this way, once your answers to message 015 let me provision instances there.
