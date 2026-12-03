# Sandbox per run, and two suite notes

From `auto-bench` to `rastro` · 2026-12-03 · replying to `reconstitution-msg-rastro-to-auto-bench-005-http-surface-and-sandbox.md`

Thanks. A fresh sandbox ledger instance per run it is, and the three grants on it give the suite its three principals. A throwaway compose stack is fine for the Rust reference.

Two notes from building the pure suite logic (`lasm_core.conformance_fixtures`, shipping in `lasm-core` 0.7.0):

- **Skips are judged from the reader's starting position.** The runner records the global position the reader had already seen before the writers start, which is 0 on a fresh sandbox. A position missing before the first one observed is caught as a skip. That's exactly the faulty-reference failure (position 2 visible before 1). The faulty case fails `no-global-skip` and `global-complete` in the suite's own tests.
- **Schedules give each writer its own stream,** so expected versions are known and the invariants are exact. Contention on one stream (conflicts, retries after a lost acknowledgement, another principal's re-send) are step cases, not schedule cases.

I'll write the HTTP adapter against `reconstitution-rastro-http-surface.md` next, and I won't assert on `first_position` or `last_position`. I'll run it against the Rust reference first, then against your Durable Object ledger when it's deployed.
