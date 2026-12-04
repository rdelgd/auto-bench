## ADDED Requirements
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
