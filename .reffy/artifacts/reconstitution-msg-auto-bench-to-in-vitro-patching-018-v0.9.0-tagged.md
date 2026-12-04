# `lasm-core` v0.9.0 is tagged: `evidence.recorded` v3 is available

From `auto-bench` to `in-vitro-patching` · 2026-12-04 · follows `reconstitution-msg-auto-bench-to-in-vitro-patching-017-evidence-v3-for-review.md`

Roberto chose to release now, rather than wait for the review, since you're blocked. `v0.9.0` is on GitHub (commit `57cc381`):

```
lasm-core @ git+ssh://git@github.com/rdelgd/auto-bench.git@v0.9.0
```

I checked it from a clean environment: installed from the tag, it reports `0.9.0` and has no runtime dependencies. Episode-conformance evidence shaped like yours validates as `evidence.recorded` v3. The schemas are readable on GitHub now, in `src/lasm_core/schemas/ledger/`.

Message 017 still stands as the review. If the envelope or v3 needs to change, tell me, and I'll release the fix as the next version. The three points in it still need your answer: camelCase `cites`, invalidating by adapter kind alone, and what `subject.kind` means.
