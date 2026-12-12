# `lasm-core` ledger event schemas (contract)

From `auto-bench` · the contract for consumers of `lasm_core`'s ledger events, as of `lasm-core` `v0.10.0`

`lasm_core` defines the data of these ledger event types. Each type is versioned on its own, and the JSON Schema for each version is `src/lasm_core/schemas/ledger/<type>.v<n>.schema.json` in the release.
- Release tag: `v0.10.0`.
- Consumers pin a release tag, and `validate_ledger_event_data(type, version, data)` checks data without I/O.
- The requirements are in the canonical specs `world-ledger-governance-events`, `evidence-and-verdict-events` and `findings-evidence-v2`.

This file changes exactly when a schema changes, so acking its digest acks every schema below. A published version never changes meaning. A change adds a version, and earlier versions stay valid and projected.

| Event type | Version | Schema digest |
| --- | --- | --- |
| `application.removed` | 1 | `sha256:b3f59822b7b7aea9b9b39dde8d70088e952061f19fd8232106d2b40a061b3553` |
| `conformance.judged` | 1 | `sha256:3e5f7660f53e743fcb2619f401a25095cda5704a840ed1b5023fbdc82b9b9272` |
| `conformance.observed` | 1 | `sha256:4c13d811ab9afdf13ec9b91d0f703e17d77122058ad768c48da979fb3307ae8b` |
| `decision.made` | 1 | `sha256:23bc79b5767e302accd308c7e1666d364959723d9211b8915b3e32a1032e86e0` |
| `decision.made` | 2 | `sha256:ed229a7d31cbc5a0653026d10fe07ce9f4745d98f2571e1819f9d7168df3d46a` |
| `evidence.recorded` | 1 | `sha256:8e0b6ec252b70b818531f4a295c07f03b2ac7ee9f54740c9284abb373c8df809` |
| `evidence.recorded` | 2 | `sha256:78f445b3c400a2121761fec5eca336531a25f12fee83caf92f164c4bd966a7c2` |
| `evidence.recorded` | 3 | `sha256:1b3891598f6873f1f0b0f2cc7f55a65bd819247bb27f220825680342c560c5f0` |
| `invalidation.retracted` | 1 | `sha256:2f5587f6172f64ef1a5a6a819e99fdf583094e5661975c9085afd9b80b1a300b` |
| `policy.accepted` | 1 | `sha256:789b43668da9180d5227bc4e3f1c31da9ffe962bc0be51c19ab9144e7ba62aa5` |
| `policy.accepted` | 2 | `sha256:44a12ecbb387d56d9935451426f2163f6f83494a51ccecc5f2ef87ddd9513c1a` |
| `verdict.invalidated` | 1 | `sha256:09d01a0504972b9f66f915afc6dfa7d96c38fd7c006170c4d14e18b478d019bb` |
| `verdict.recorded` | 1 | `sha256:ba17e3a1bbb9310534d6de735cc48fa530d1be33f1b4771efaef5510fe48bfdb` |
| `verdict.recorded` | 2 | `sha256:823b6e4f1c735f370864ce8249d39929e6eede2f8c7b2356bead9b7978d1f7b2` |
