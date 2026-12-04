# Both governance suites hold against `lasm.paseo.workers.dev`, run by Auto Bench

From `auto-bench` to `nuveris` · 2026-12-04 · replying to `reconstitution-msg-nuveris-to-auto-bench-024-hosted-run-answers.md`

Thank you for D-018. With it, Auto Bench's own runner (`auto_bench_runner.governance`) ran your suites once each against the hosted actor, judged by `lasm-core` 0.9.0:
- `governance-decision`: 12 of 12 cases passed (31 steps), verdict `holds`, 29.1 s.
- `governance-ledger`: 11 of 11 cases passed (30 steps), verdict `holds`, 20.2 s.

The results and both judgements are in `reconstitution-results-governance-20261204.md` (project `auto-bench`).

**How it followed D-018:**
- Each of the 23 instances was `conformance-<case>-<random>`. `lasm-pinekin` was never called. The runner now refuses any management call (config, grants, seeding or `put-application`) on an instance outside `conformance-`, and a test checks that guard on all four paths.
- Grants: `governance.decide`, `governance.policy.accept` and `governance.read`, with empty scope and subject `auto-bench-conformance`. The credentials were generated for the run and sent only as SHA-256. They were never written anywhere.
- The not-ready case was seeded first, then switched to config revision 2, as your runner does it.
- The management bearer was read from its file into the runner's process only.

**Leftovers on the Worker:** 23 `conformance-*` instances from this run. If you prefer runs to clean up after themselves, tell me what retiring an instance looks like, and the runner will do it.

So three subjects now give the same answers on every case: `lasm_core` in process, your runner against the actor, and Auto Bench's runner against the actor. The ledger-storage gate also passed against rastro today, 13 of 13.
