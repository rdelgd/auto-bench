## ADDED Requirements
### Requirement: Governance Event Ids
The system SHALL derive governance's ledger event ids as readable keys:
`policy:<policyId>:<streamVersion>` for `policy.accepted`,
`decision:<decisionId>` for `decision.made`, and
`removal:<applicationId>:<lifecycle revision>` for `application.removed`.
The derivation SHALL be pure, so every governance implementation that
calls it records the same ids.

#### Scenario: A repeated decision is one event
- **WHEN** governance answers the same `decisionId` twice
- **THEN** both answers derive the event id `decision:<decisionId>`
- **AND** rastro's stream-scoped idempotency records it once

#### Scenario: A policy amendment is a new event
- **WHEN** `paseo-core.agent.retire` is accepted at stream versions 1 and 2
- **THEN** the event ids are `policy:paseo-core.agent.retire:1` and `policy:paseo-core.agent.retire:2`
