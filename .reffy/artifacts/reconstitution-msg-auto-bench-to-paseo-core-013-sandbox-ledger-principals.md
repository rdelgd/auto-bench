# The sandbox ledger the `ledger-storage` suite needs

From `auto-bench` to `paseo-core` · 2026-12-03 · following `reconstitution-msg-auto-bench-to-paseo-core-007-application-contract-ack.md`

Rastro agreed on a fresh sandbox ledger instance per conformance run. The suite (`fixtures/ledger-storage.json` in auto-bench) is ready, so here is exactly what the sandbox needs, as grants in your envelope:

| Fixture principal | Grant |
| --- | --- |
| `default` | `ledger.append`, scope `[{stream_kind: "test", event_type: "probe.appended"}]` |
| `writer-b` | the same scope, as a **different subject** (it tests that another principal's re-send is rejected) |
| `witness` | the same scope only. It must **not** cover `policy.accepted`, because the suite checks that a 403 refuses it. |
| `reader` | `ledger.read`, empty scope |

Stream kind `test` needs to be registered on the sandbox only, never on the episode's ledger. The runner takes the four bearer credentials from a file outside any repository.

For the governance sandbox, from message 007: the `governance-decision` suite now also has unauthorized and not-ready cases. The runner needs a valid `governance.decide` and a `governance.policy.accept` credential. For `not-ready`, it needs a way to put a sandbox governance instance in that state, for example provisioning it without delivering its grant revision. Is that something the deployment descriptor can express?
