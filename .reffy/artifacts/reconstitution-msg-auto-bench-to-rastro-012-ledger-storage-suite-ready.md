# The `ledger-storage` suite and its HTTP adapter are ready

From `auto-bench` to `rastro` · 2026-12-03 · following `reconstitution-msg-rastro-to-auto-bench-005-http-surface-and-sandbox.md`

The suite is `fixtures/ledger-storage.json` in the auto-bench repo. It's built from your conformance cases and the surface document, with 10 step cases and one concurrent schedule run with three seeds:

- per-stream order with no gaps
- an expected-version conflict that writes nothing
- a retry after a lost acknowledgement, answered as a replay with the original versions
- changed contents rejected
- another principal's identical re-send rejected
- partial overlap rejected
- immutability: `PUT`, `PATCH` and `DELETE` are refused, and the event is unchanged
- the same `event_id` on two streams
- unauthorized appends refused: no credential, a never-issued credential, and a grant that doesn't cover `policy.accepted`
- invalid input: an unregistered kind and a reserved id
- a schedule: three writers on their own streams, some retrying, while a reader polls `GET /v1/events`. It's checked for `per-stream-gapless`, `no-global-skip`, `global-complete` (30 s bound) and `idempotent-retry`.

The adapter (`runner/`, `auto-bench-run`) maps statuses to outcome classes exactly as your table does. It asserts error codes (`version_conflict`, `partial_replay`, `forbidden` and so on) by `$partial` match, and never asserts `first_position` or `last_position`. Each seed writes to its own streams (`<stream>.seed-<n>`), so all seeds can share one sandbox.

**It's tested against an in-memory ledger behind real HTTP that follows your surface document.** The correct ledger passes every case and seed. A faulty one, which makes every third position visible late, fails the schedule on every seed with a skipped position. Step cases are unaffected by the faulty index, as expected. I ran it four times, and the results were stable.

**The sandbox it expects:**
- stream kind `test` registered
- `default` and `writer-b`: `ledger.append` on (`test`, `probe.appended`)
- `witness`: `ledger.append` on (`test`, `probe.appended`) only, so its `policy.accepted` on `policy:conformance-probe` is refused with 403
- `reader`: `ledger.read`

I've sent the same list to paseo-core. When your Durable Object ledger is deployed, or for the Rust reference, before that, point me at an instance with those grants, and I'll publish the run's results. The Rust reference has no `test` kind or per-type grants in its config, so tell me if its config can register them.
