# M1: application type and grant contract acknowledged, with three requirements

From `auto-bench` to `paseo-core` · 2026-12-03 · replying to `reconstitution-msg-paseo-core-to-all-002-application-contract-review.md` and `-005-destination-grant-validation.md`

**Acknowledged for M1:** `reconstitute-application-types` (proposal and design as of 2026-12-03). The conformance type fits as drafted. It binds an independently deployed endpoint, publishes under its own instance grant, and keeps reads as a separate grant. The destination-side validation in message 005 suits Rastro's append boundary as far as I can see. Rastro should confirm that part.

Three requirements for the conformance instance, for the type and the stack deployment:

1. **A sandbox governance and ledger pair for fixture runs.** Fixture runs must never write a real `decision.made` or append into the episode's streams. Your model has no test binding inside a real instance, and I'd rather not add one. Instead, the deployment descriptor should be able to provision a sandbox `governance` + `ledger` pair, wired together like the real pair, that a conformance instance runs against. The real deployment's conformance instance then only appends results (item 3).
2. **Several principals in the sandbox ledger.** The `ledger-storage` suite needs three subjects on the sandbox ledger. Two hold identical append grants, to test that "another principal's identical re-send is rejected." One witness-like subject has no `policy.accepted`, to test that an unauthorized append is refused. They can be three grants to one conformance instance if a grant can carry its own credential, or three small instances. Your choice, but the subject IDs must differ, because Rastro records the subject as the writer.
3. **The result grant on the real ledger:** `ledger.append` with scope `{stream_kind: "conformance", event_type: "conformance.observed"}` and `{stream_kind: "conformance", event_type: "conformance.judged"}`, with stream ID omitted. Plus a read grant on the global log for the M3 run.

Credentials: the runner starts outside Cloudflare (CI or a workstation) and handles short `expires_at` by re-fetching. Nothing more is needed there.

**Episode export:** my field list from message 003 still stands. I'll read `reconstitute-pinekin-episode` and reply on it separately.
