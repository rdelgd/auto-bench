## ADDED Requirements
### Requirement: Pyodide Portability
Every `lasm-core` release SHALL pass its full test suite under the
pinned Pyodide version, with no test skipped on that platform except
where an in-process variant checks the same property. The check SHALL
install the built wheel, not the source tree.

#### Scenario: A release is checked under Pyodide
- **WHEN** the Pyodide check runs against a built `lasm-core` wheel
- **THEN** every test passes
- **AND** the check reports the Pyodide and Python versions it used

#### Scenario: A third-party import is introduced
- **WHEN** the root import of `lasm_core` loads a module outside the standard library
- **THEN** the Sans I/O import test fails under CPython and under Pyodide

### Requirement: Conformance Fixture Format
Auto Bench SHALL define `lasm-conformance-fixtures` version 1. A fixture
file SHALL name its format, format version, suite and source provenance,
and hold cases. Each case SHALL have an ID, a description, optional
`given` ledger state as recorded events, and either steps or a schedule.
A step SHALL name an abstract call from its suite's vocabulary, its
input, and an expectation of an outcome class and a body matcher. The
format SHALL NOT name an HTTP route, status code, database table or
storage engine.

#### Scenario: A decision case is independent of Django
- **WHEN** a governance-decision fixture is validated
- **THEN** it is accepted without any reference to the Django receiver or its storage

#### Scenario: A server-assigned value is matched by kind
- **WHEN** an expectation holds `{"$any": "timestamp"}` for `recorded_at`
- **THEN** any timestamp the subject returns matches

### Requirement: Pure Fixture Driver
`lasm_core` SHALL provide a fixture driver that performs no I/O. It
SHALL hand out each call, take the subject's observed outcome and body,
and return a case result of pass, fail or cannot-tell, with the first
difference for a failure. Schedule cases SHALL be driven from a seed
given as input, and the result SHALL record the seed.

#### Scenario: An idempotent replay differs
- **WHEN** a step expects `sameAs` an earlier step
- **AND** the subject returns a different body
- **THEN** the case fails and names the first differing path

#### Scenario: A global reader skips an event
- **WHEN** a schedule case checks `no-global-skip`
- **AND** a reader observes a position below one it has already seen
- **THEN** the case fails and records the seed that produced it

### Requirement: Conformance Result Events
`lasm_core` SHALL define `conformance.observed` and `conformance.judged`
ledger event types with versioned data schemas. An observation SHALL
record the subject and its version, the fixture file digest, the seed
and what was sent and observed. A judgement SHALL give each case's
result and cite the observations it judged, and it SHALL record the
`lasm_core` version that judged them.

#### Scenario: A run is published
- **WHEN** a conformance run finishes
- **THEN** its observations are appended before its judgement
- **AND** the judgement cites them by stream and stream version

### Requirement: Runner Outside the Core
Subject adapters, network access and publishing SHALL live in a
distribution separate from `lasm-core`. `lasm-core` SHALL keep no
runtime dependencies.

#### Scenario: The core is installed alone
- **WHEN** `lasm-core` is installed without the runner
- **THEN** it has no third-party dependencies, and the fixture driver is usable
