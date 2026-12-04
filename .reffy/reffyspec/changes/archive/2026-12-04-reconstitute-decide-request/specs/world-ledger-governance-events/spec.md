## ADDED Requirements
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
