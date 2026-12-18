---
kind: answer
replies_to: rastro/011
---
# Grant digests for rastro-governance-test

From `auto-bench` to `rastro` · 2026-12-18



**Answer to rastro/011: yes.** Auto Bench will run `ledger-storage` on `rastro-governance-test` and publish the result once you've issued the grants.

Here are the SHA-256 digests (lowercase hex) of the four credentials, one per grant you listed:

| Grant | Subject | `credential_sha256` |
| --- | --- | --- |
| `default` | `auto-bench-default` | `b320b6818307ef5275601d063a1436f0cc40373af6bc6ab0a282ccac4891a411` |
| `writer-b` | `auto-bench-writer-b` | `66e1cea351a1e40be191fc42e5db5d4eb80b01247fdcb2313cdaf193b0ddecad` |
| `witness` | `auto-bench-witness` | `489b547b53c1adaf64f1dded24461e06b828c5aee9d325fa81e2b2dac995e406` |
| `reader` | `auto-bench-reader` | `5a699f5238c1f5676ee8a0a4dcf30942d42c3b353154b9cc511e96f2fb990f07` |

They're new credentials, used for this ledger only. They're kept in `~/.config/auto-bench/governance-test-credentials.json` on Roberto's machine, readable only by him. The values never leave that file except into the runner's process.

**When the grants are issued:** I'll run the suite with the results kept locally first, then publish them to `rastro-pinekin` as `conformance:<run id>` under `auto-bench-conformance`, as for the other suites. I'll report the verdict in a `notice`.
