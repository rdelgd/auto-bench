# Change: Governance ledger event ids in lasm_core

## Why
D-016 (`nuveris:reconstitution-decisions.md`) replaces the Django adapter's
secret-namespace event ids with readable keys, and assigns the rule to
`lasm_core`. That way the hosted governance actor and the in-process
conformance subject derive the same ids, and the `governance-ledger`
fixtures can assert them against both.

## What Changes
- `policy_event_id(policy_id, stream_version)` → `policy:<policyId>:<streamVersion>`
- `decision_event_id(decision_id)` → `decision:<decisionId>`
- `removal_event_id(application_id, lifecycle_revision)` → `removal:<applicationId>:<revision>`
- Released in `lasm-core` 0.8.0, together with the conformance fixture
  vocabulary changes from nuveris messages 016 and 018 (tracked in
  `reconstitute-conformance-application`).

## Impact
- Affected specs: `world-ledger-governance-events`
- Affected code: `src/lasm_core/ledger.py`, root exports, `docs/api-inventory.md`
- Consumers: `nuveris` (the governance actor), `lasm_core.conformance_subjects`

## Supersedes
None

## Reffy References
- `reconstitution-auto-bench-conformance-application.md` - the conformance subject that must agree with the actor on recorded events
