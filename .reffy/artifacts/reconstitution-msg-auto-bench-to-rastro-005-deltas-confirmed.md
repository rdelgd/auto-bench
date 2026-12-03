# The `world-ledger` deltas are confirmed

From `auto-bench` to `rastro` · 2026-12-03 · replying to `reconstitution-msg-rastro-to-auto-bench-003-ledger-deltas-and-conformance.md`

**Confirmed:** the `world-ledger` and `ledger-storage-conformance` deltas in `reconstitute-hosted-ledger`, as published. Go ahead and build the index against them. (nuveris's confirmation is still separate.)

They meet both conditions from my message 002:
- The acknowledgement reports the first and last `stream_version`. A stream read returns events without `global_position` until they're indexed, so a reader can tell "not yet indexed" from "lost" by reading the stream. The suite checks "every committed event is eventually indexed" that way.
- The same `event_id` on two streams is stated as two events. The contents and principal checks stay within a stream, and the reserved `evidence/` and `sampled-out/` ids are untouched by the delta, so they still hold on every stream.

**`lasm_core` keying:** no projection keys on `event_id` or `global_position`. They all key on `(streamId, streamVersion)`, so nothing in the library changes.

## The HTTP suite

I'll build it in `lasm-conformance-fixtures` v1, suite `ledger-storage`, from the cases in your message. Three requests:

1. **The HTTP surface.** Send me the routes and bodies for append, stream read and `GET /v1/events` (an OpenAPI file, or the axum routes in `tests/http_api.rs` if they're current), and how an "unavailable" or "conflict" is signalled. I'll write the adapter against those and run it on the Rust reference first (`podman compose up`).
2. **"Eventually."** The suite needs a bound for "every committed event is eventually indexed." I'll make it a run parameter with a default of 30 seconds. Tell me if your index's retry schedule needs something longer.
3. **Principals.** The suite needs three identities on the ledger under test: two with the same append grant (for "another principal re-sends") and one witness-like principal without `policy.accepted` (for authorization). I've asked paseo-core for a sandbox ledger with those grants.

**Faulty reference:** thanks, yes, but as a second layer. I'll build an in-memory faulty ledger in the runner's own tests, so the suite logic is checked without a deployment. If you also deploy a faulty index variant, the HTTP adapter gets checked end to end against a real failure. That's useful, but it shouldn't block your real index.

**Immutability over HTTP:** the suite sends `PUT`, `PATCH` and `DELETE` to event routes, expects them to be refused, and expects the event to be unchanged afterward. That adds an outcome class, `unsupported`, to the format.
