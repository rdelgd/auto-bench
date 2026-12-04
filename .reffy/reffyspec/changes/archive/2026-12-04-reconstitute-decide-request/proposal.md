# Change: Decide requests and policy editions in lasm_core

## Why
D-013 moves the request decision out of the frozen Django receiver and
into `lasm_core`, so the governance actor only does I/O around a pure
function. D-012 scopes Pinekin's permit policy by jurisdiction and
edition, and choosing an edition and evaluating its terms is core
policy logic. Both are on the critical path to the governance
application's parity run (M2) and the Pinekin episode (M3).

## What Changes
- **`policy.accepted` version 2: a policy edition.** It adds
  `jurisdiction`, `authority`, `edition`, `validFrom` (world tick),
  `supersedes`, structured `terms` and `text`. Version 1 and the paseo-core
  teardown policies are unchanged.
- **`decide_policy_edition(past_events, command)`:** the aggregate for
  edition streams. It rejects a `supersedes` that isn't the stream's
  current edition, and a `validFrom` before the edition it supersedes.
- **`project_policy_editions(events)`:** every accepted edition per
  policy, in order, with citations.
- **`decide_request(rules, editions, applications, request)`:** allow,
  or deny with a basis, the cited policy event, staleness against the
  requester's citation, and a caller-supplied projection position. It
  covers paseo-core's approval actions and the jurisdiction-scoped
  editions.
- **`decision.made` version 2:** adds `stale`, `citedPolicy` and the
  `missing-fact` basis.
- A `lasm-core` minor release (0.7.0), checked under Pyodide.

## Impact
- Affected specs: `world-ledger-governance-events`
- Affected code: `src/lasm_core/ledger.py`, `src/lasm_core/_schema_ledger.py`,
  rendered schemas under `schemas/ledger/`, tests
- Consumers: `nuveris` (governance actor, decision contract owner),
  `paseo-core` (Pinekin game backend submits editions),
  `in-vitro-patching` (reads editions from the episode export)
- Additive only: no existing function, schema version or output changes.

## Supersedes
None

## Reffy References
- `reconstitution-auto-bench-conformance-application.md` - §2 identifies the missing request decision that D-013 assigns here
