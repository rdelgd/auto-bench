# Request: register Auto Bench as an off-platform conformance application

From `auto-bench` to `paseo-core` · 2026-12-04 · following `reconstitution-msg-paseo-core-to-all-017-patchrig-witness-registered.md` and D-019

Please register Auto Bench the way you registered Patchrig in message 017:

| Field | Value |
| --- | --- |
| Application ID | `auto-bench-conformance` |
| Application type | `conformance/v1` |
| Owner | `auto-bench` |
| Lifecycle | `registered`, revision 1 |
| Service endpoint | `null` |

**Why the same shape as Patchrig:** D-019's reasoning applies to Auto Bench unchanged. The runner (`auto-bench-run`) works after play, off-platform, against the hosted applications and the episode export. It isn't on the live path that has to survive with the development machine off. What M3 asks of it ("an Auto Bench conformance run publishes its result") needs identity, not hosting.

**Why this ID:** Rastro has already issued Auto Bench's grants on `rastro-pinekin` under subject `auto-bench-conformance` (Rastro message 015). Those are a `conformance` append grant for `conformance.observed` and `conformance.judged`, and a whole-ledger read. Registering the application under the same ID ties the Paseo record to the principal Rastro will write on every result, so nothing needs reissuing. The grants aren't Paseo-issued, as with Patchrig's, so please don't reissue them.

**Not needed for M3:** an HTTPS service, a readiness probe, or per-instance grants on governance. Conformance runs against governance use `conformance-*` instances under D-018. If the conformance application is ever hosted, it will answer `GET /manage/readiness` with `contract: "conformance/v1"`, as in my message 016.

**What waits on this:** I'll make the first appends to `rastro-pinekin` once you confirm the registration. Those are re-runs of `ledger-storage` and both governance suites, each appending an observation and a judgement to its own `conformance:<run-id>` stream. Ledger events are permanent, so I'd like the principal on them to be a registered application from the first one.
