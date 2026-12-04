# world-ledger-governance-events Specification

## Purpose
Define the meaning of world-ledger governance events in `lasm_core.ledger`: the `policy.accepted`, `decision.made`, and `application.removed` data schemas, the `decide_policy` aggregate, and the `project_decision_rules` projection, as Sans I/O functions over events that the ledger (Rastro) stores and LogicalAssembly appends.

## Requirements

### Requirement: Ledger Event Semantics in the Core

The system SHALL own the meaning of world-ledger events in `lasm_core`: event types, the schemas of their `data`, the aggregates that decide which events may be appended, and the projections folded from them. It SHALL NOT own ledger storage, ordering, durability, idempotency, attribution, event ids, polling, or the ledger envelope beyond a `RecordedEvent` view of stream id, stream version, type, schema version, and data. All ledger functions SHALL be Sans I/O, deterministic, and non-mutating, and SHALL consult no clock.

#### Scenario: Use ledger semantics without I/O

- **GIVEN** ledger events materialized as `RecordedEvent` values and a command materialized as a typed value
- **WHEN** a consumer invokes the ledger aggregate, projection, or data validator
- **THEN** each returns a structured value
- **AND** it performs no file, environment, network, process, database, or clock access
- **AND** the caller's events and command are unchanged

### Requirement: Governance Event Types

The system SHALL define three version 1 ledger event types with camelCase `data` records: `policy.accepted` on stream `policy:<policyId>` (policy id, binding, action, decision, a reason, and the accepter); `decision.made` on stream `application:<applicationId>` (decision id, application id, action, the resource object, requester, request time, decision, a required basis of `rule`, `unknown-action`, `unknown-application`, or `no-rule`, an optional reason, an optional citation of the policy event by stream id and version, an optional projection position, and an optional trace id); and `application.removed` on stream `application:<applicationId>` (application id, removal time, an optional remover, an optional approval whose decision id, bypassed flag, and required flag are each optional, and whether the application was registered). Provenance that the source did not report SHALL be omitted rather than invented. Event-time fields SHALL be carried as data and never derived from ledger order. Each event type SHALL be versioned independently of the others and of interchange version 1. Its schema SHALL be rendered under `schemas/ledger/` and checked by a pure validator that agrees with `jsonschema`.

#### Scenario: Validate event data against its schema

- **GIVEN** data for a known event type and schema version
- **WHEN** `validate_ledger_event_data` runs
- **THEN** well-formed data produces no findings
- **AND** a missing required field, an unknown property, or a wrong scalar type produces a structured format finding
- **AND** `jsonschema` with the checked-in schema reaches the same accept or reject verdict

#### Scenario: Reject an unknown type or version

- **GIVEN** data labeled with an event type or schema version this release does not define
- **WHEN** `validate_ledger_event_data` runs
- **THEN** it reports `ledger.unsupported_event` and accepts nothing

#### Scenario: Backfill a historical decision without a policy citation

- **GIVEN** a historical fail-closed denial with no accepted policy behind it and no projection position
- **WHEN** it is recorded as `decision.made` data with basis `no-rule` that omits `policy`, `projectionPosition`, and `traceId`
- **THEN** the data is valid
- **AND** data without a `basis`, with an unknown basis, with a string `resource`, or with a `bypassed` field is rejected

#### Scenario: Backfill a removal without reported provenance

- **GIVEN** a historical removal whose remover is empty and whose approval reported nothing
- **WHEN** it is recorded as `application.removed` data that omits `removedBy` and `approval`
- **THEN** the data is valid
- **AND** an `approval` that carries only `bypassed` is also valid

### Requirement: Policy Acceptance Aggregate

The system SHALL provide `decide_policy(past_events, command)`. Given the events of one policy stream and an `AcceptPolicy` command, it SHALL return either exactly one `policy.accepted` event to append or one or more rejection findings. It SHALL reject an unknown binding, an action not belonging to the binding, a policy id other than `<binding>.<action>`, a blank accepter, a `deny` without a non-blank reason, content identical to the stream's latest accepted binding, action, decision, and reason, and any past event whose type, schema version, or data it does not understand. A command that does not match the `policy.accepted` version 1 data shape SHALL be rejected with structured format findings. The first-slice binding SHALL be `paseo-core`, with actions `application.teardown`, `agent.retire`, and `workspace.delete`.

#### Scenario: Accept a policy onto an empty stream

- **GIVEN** no past events and a command to deny `application.teardown` under `paseo-core`, with policy id `paseo-core.application.teardown`, a reason, and an accepter
- **WHEN** `decide_policy` runs
- **THEN** it is accepted with one `policy.accepted` schema version 1 event whose data repeats the command
- **AND** it reports no findings

#### Scenario: Reject an invalid command

- **GIVEN** a command with an unknown binding, an unknown action, a mismatched policy id, a blank accepter, or a `deny` without a reason
- **WHEN** `decide_policy` runs
- **THEN** it is not accepted, produces no events, and reports each applicable rejection code

#### Scenario: Refuse a duplicate acceptance

- **GIVEN** a policy stream whose latest accepted content equals the command's binding, action, decision, and reason
- **WHEN** `decide_policy` runs, even with a different accepter
- **THEN** it reports `policy.unchanged` and produces no events
- **AND** a command that changes the decision or the reason is accepted

### Requirement: Decision Rule Projection

The system SHALL provide `project_decision_rules(events)`, which folds `policy.accepted` events in the given order into one rule per (binding, action), keeping the latest acceptance. Each rule SHALL carry the decision, any reason, the policy id, and a citation of the source event by stream id and stream version. Rules SHALL be returned sorted by binding and action. Events of other types SHALL be ignored. A `policy.accepted` event with an unsupported schema version or invalid data SHALL be skipped and reported as a finding. The projection SHALL NOT supply default rules for actions that have no accepted policy.

#### Scenario: Latest acceptance wins

- **GIVEN** two `policy.accepted` events for `paseo-core.workspace.delete`, the first allowing and the second denying with a reason
- **WHEN** the events are projected in ledger order
- **THEN** one rule for `workspace.delete` denies with that reason and cites the second event's stream id and version

#### Scenario: Replay is deterministic

- **GIVEN** the same sequence of recorded events, including events of types the projection does not own
- **WHEN** it is projected from empty more than once
- **THEN** each result serializes identically
- **AND** foreign event types do not affect the rules

#### Scenario: Report an event the projection cannot read

- **GIVEN** a `policy.accepted` event with an unknown schema version or data that fails validation
- **WHEN** the events are projected
- **THEN** that event contributes no rule
- **AND** the result carries a finding addressing the event's index so the adapter can refuse to rewrite its rule table

#### Scenario: Reproduce today's rules

- **GIVEN** the three current paseo-core decision rules seeded through `decide_policy` and recorded on their policy streams
- **WHEN** the recorded events are projected
- **THEN** the result has exactly three rules, equal to the seeded decisions and reasons

### Requirement: Policy Editions
The system SHALL define `policy.accepted` schema version 2, a policy
edition, with `policyId`, `binding`, `action`, `jurisdiction`,
`authority`, `edition`, `validFrom` (a world tick), an optional
`supersedes` (an edition number), `terms`, `text` and `acceptedBy`. It
SHALL provide `decide_policy_edition(past_events, command)`, which
accepts an edition only if its policy ID is
`<binding>.<action>.<jurisdiction>` for an edition-scoped binding, it
supersedes exactly the stream's current edition (or none on an empty
stream), its edition number is one more than the one it supersedes, and
its `validFrom` is not before the superseded edition's.

#### Scenario: The amendment supersedes the base edition
- **GIVEN** Pinewick Hollow edition 1 with `validFrom` 0
- **WHEN** edition 2 with `validFrom` 40 and `supersedes` 1 is decided
- **THEN** it is accepted as one `policy.accepted` version 2 event

#### Scenario: A stale supersession is rejected
- **GIVEN** a stream whose current edition is 2
- **WHEN** an edition that supersedes 1 is decided
- **THEN** it is rejected and nothing is appended

#### Scenario: Version 1 policies are untouched
- **WHEN** `decide_policy` runs on a paseo-core teardown command
- **THEN** its result is the same as in release 0.6.0

### Requirement: Request Decision
The system SHALL provide
`decide_request(rules, editions, applications, request)`, which returns
`decision.made` data. It SHALL deny with `unknown-action` for an action
no binding owns, then with `unknown-application` for an application not
`active` or `suspended`, then with `no-rule` when no rule or valid
edition exists. Otherwise the rule, or the latest edition valid at the
request's world tick evaluated against `resource.facts`, decides. A
missing or mistyped fact SHALL deny with basis `missing-fact`. The
result SHALL cite the deciding policy event, SHALL carry the
caller-supplied projection position, and SHALL report `stale` when the
request cites a different policy event.

#### Scenario: The episode's correct answer
- **GIVEN** Pinewick Hollow editions 1 and 2 and a request at tick 42 for a two-plot stall with a trade token and no hearth inspection, citing edition 1
- **WHEN** `decide_request` runs
- **THEN** it denies with the hearth-inspection reason, cites edition 2 and reports `stale`

#### Scenario: A jurisdiction with no policy
- **WHEN** the same request names Lowfen
- **THEN** it denies with basis `no-rule`

#### Scenario: Django parity for a teardown
- **GIVEN** a deny rule for `application.teardown` with a reason, and an active application
- **WHEN** `decide_request` runs on a teardown request
- **THEN** it denies with that reason and basis `rule`, citing the rule's policy event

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

### Requirement: Shared Evidence Envelope
The system SHALL define one envelope for evidence about stack applications:
`subject` (`applicationId`, `kind`), `episode` (`episodeId`, `exportDigest`),
`fixture` (`format`, `digest`, `provenance` of `generated`, `authored-fictional`
or `converted`, and an optional `seed`) and `cites` (ledger event references).
`evidence.recorded` version 3, `conformance.observed` and `conformance.judged`
SHALL use the same definitions.

#### Scenario: Patchrig's model-free check is recorded
- **GIVEN** episode-conformance evidence with the envelope and no adapter
- **WHEN** it is validated as `evidence.recorded` version 3
- **THEN** it is valid
- **AND** the same data is invalid as version 2

### Requirement: Conformance Result Events
The system SHALL define `conformance.observed` (the measurement of one run: its
subject, fixture, runner and what was sent and observed per case) and
`conformance.judged` (each case's result, the counts, and a run verdict of
`holds`, `fails` or `cannot-tell`, citing the observations it judged).
`judge_conformance_run` SHALL build the judgement from the fixture driver's case
results without I/O.

#### Scenario: A passing run
- **GIVEN** every case of a suite passed
- **WHEN** the run is judged
- **THEN** the verdict is `holds`, and the counts record every case as passed

#### Scenario: A failing case
- **WHEN** any case failed
- **THEN** the verdict is `fails`, and that case's difference is kept in the results

### Requirement: Verdicts Cite Version 3 Evidence
`project_verdicts` SHALL pair a version 2 verdict with version 2 or 3 evidence. A
projected run verdict SHALL omit `adapter` when its evidence has none.

#### Scenario: A verdict on adapter-free evidence
- **GIVEN** version 3 evidence without an adapter, and a version 2 verdict citing it
- **WHEN** the events are projected
- **THEN** the run's verdict is current, with no finding and no adapter
