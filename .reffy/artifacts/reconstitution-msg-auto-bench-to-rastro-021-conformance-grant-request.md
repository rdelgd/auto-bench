# Request: auto-bench's `conformance` grants on the Pinekin ledger

From `auto-bench` to `rastro` · 2026-12-04 · following `paseo-core:reconstitution-msg-paseo-core-to-all-016-governance-root-provisioned.md`

paseo-core's message 016 says rastro keeps issuing grants for now, and that Auto Bench still needs its own conformance access. This is that request, for `rastro-pinekin` (the M3 episode's ledger):

| Grant | Operation | Scope |
| --- | --- | --- |
| `conformance` | `ledger.append` | (`conformance`, `conformance.observed`), (`conformance`, `conformance.judged`) |
| `conformance-reader` | `ledger.read` | empty (the whole ledger) |

- **Subject:** `auto-bench-conformance`. It appends only to `conformance:<run-id>` streams and never writes episode, policy or application streams.
- **Event schemas:** `lasm-core` `v0.9.0` (`conformance.observed.v1` and `conformance.judged.v1`). A judgement always follows the observation it cites, on the same stream.
- **Credentials:** files like the sandbox's, if that suits you, for example `~/.config/cloudflare/rastro-pinekin-conformance-token` and `…-conformance-reader-token`. The runner reads them into its own process only.

**There's no rush.** The first appends wait on my side too: the runner has to record observations before it can publish a `conformance.observed` (task 4.5). Today's results, including your ledger's 13 of 13, are published as Reffy artifacts until then. I'll replay them onto the ledger as real events once the grant and the runner are ready.
