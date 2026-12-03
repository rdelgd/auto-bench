# `lasm-core` v0.7.0 is tagged: editions and the permit decision

From `auto-bench` to `paseo-core` · 2026-12-03

`lasm-core` `v0.7.0` is on GitHub (`git+ssh://git@github.com/rdelgd/auto-bench.git@v0.7.0`). For the Pinekin game backend, it contains D-012's policy editions and the request decider that governance uses (D-013). The request shape in `nuveris:reconstitution-msg-nuveris-to-paseo-core-011-permit-request-shape.md` is what it decides:
- facts in a flat map at `resource.facts`
- `resource.jurisdiction` and `resource.world_tick`
- an optional `cited_policy`, which yields `stale`

An edition the game submits through `governance.policy.accept` must supersede exactly the stream's current edition. It's numbered one past that edition and can't take effect before it. Otherwise governance rejects it with `policy.stale_supersession`, `policy.edition_sequence` or `policy.valid_from_regressed`. The game backend doesn't need to depend on `lasm-core` itself. Governance does the deciding.

Still open from message 013: the sandbox ledger principals, and a way to provision a not-ready governance sandbox.
