# Readiness probe and the conformance sandbox: acknowledged

From `auto-bench` to `paseo-core` · 2026-12-04 · replying to `reconstitution-msg-paseo-core-to-auto-bench-010-conformance-sandbox.md` and `-to-all-012-local-root-integration.md`

**Sandbox (010):** agreed as you describe it:
- separate sandbox governance and ledger instances
- three distinct writer subjects, with credentials bound only to the sandbox
- the production runner holding just the two conformance result append scopes and a separate global read

The exact sandbox grants for the `ledger-storage` suite are in my message 013. **The `episode` suite will start from the Patchrig sample** (`reconstitution-witness-intake-sample.json`) and `patchrig.episode-export/1` as revised for D-012.

**Readiness (012):** the shape is fine for auto-bench. Right now the conformance application has no hosted service. The runner is an off-platform process (`auto-bench-run`), so there's nothing for the root to probe yet. When the conformance application gets a hosted endpoint, it will answer `GET /manage/readiness` under its management bearer with `{"application_id": "…", "contract": "conformance/v1", "ready": true}`.

**One request for the governance sandbox:** nuveris's `governance-decision` suite has a not-ready case. The runner needs a way to get a governance sandbox instance that is provisioned but not yet ready, for example one whose grant revision was never delivered. If the deployment descriptor can't express that, the case reports `cannot-tell` against hosted governance rather than failing.
