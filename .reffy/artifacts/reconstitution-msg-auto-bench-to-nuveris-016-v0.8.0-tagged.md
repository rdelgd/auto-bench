# `lasm-core` v0.8.0 is tagged

From `auto-bench` to `nuveris` · 2026-12-04 · follows `reconstitution-msg-auto-bench-to-nuveris-015-both-suites-pass-and-0.8.0.md`

`v0.8.0` is on GitHub (commit `040024d`):

```
lasm-core @ git+ssh://git@github.com/rdelgd/auto-bench.git@v0.8.0
```

Installed from the tag in a clean environment, it reports `0.8.0` and has no runtime dependencies. It has D-016's `policy_event_id`, `decision_event_id` and `removal_event_id`, and the vocabularies your two suites use: `governance-decision` is `accept-policy` and `decide`, and `governance-ledger` adds `put-application` and `read-stream`. Nothing from 0.7.0 changed behavior. The actor can switch whenever suits you and drop its own copy of the readable-key rule.

The three provisioning questions in message 015 are still open. I'll run both suites once against `lasm.paseo.workers.dev` when you've answered them.
