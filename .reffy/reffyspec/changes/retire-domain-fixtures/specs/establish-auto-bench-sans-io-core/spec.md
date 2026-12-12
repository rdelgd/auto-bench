## MODIFIED Requirements
### Requirement: Scenario Model

The system SHALL model an Auto Bench episode as a serializable fixture containing business context, expected user intent, an episode-scoped LogicalAssembly reference set, expected Lasm projections and control surfaces including harnesses, skills, MCP servers, MCP primitives, and weight patches, initial operational state, actor-relevant observations, permitted or prohibited transitions, acceptable or prohibited outcomes, and evaluation expectations. Expected weight patch ids MAY be omitted, and omission SHALL mean none are expected. The business context's `domain` SHALL be a free string naming the episode's business area; the core SHALL NOT fix a domain vocabulary.

#### Scenario: Define a Lasm evaluation episode

- **GIVEN** an Auto Bench episode for a business workflow in any domain
- **WHEN** the episode is represented with `lasm_core`
- **THEN** it identifies the assembly version and entries governing the episode
- **AND** it defines the initial state and the state transitions and outcomes needed to judge success or failure
- **AND** it references the harness, skill, MCP, weight patch, and authority projections through which the agent encounters or changes that reality
- **AND** it can be validated without an external datastore or runtime integration

#### Scenario: Name the episode's domain freely

- **GIVEN** a business context whose `domain` is any non-empty string
- **WHEN** the conformance case is validated or decoded as a version 1 document
- **THEN** the domain value produces no finding

#### Scenario: Expect a weight patch

- **GIVEN** a scenario whose expected control surfaces name a weight patch id
- **WHEN** the conformance case is validated
- **THEN** an expected id with no matching weight patch fixture is reported as a scenario reference finding
- **AND** duplicate ids across harnesses, skills, MCP servers, MCP primitives, and weight patches are reported once each

### Requirement: Structured Evaluation Results

The system SHALL enable Auto Bench to evaluate a Lasm using structured dimensions for intent fidelity, semantic fidelity, reality-model validity, state and outcome validity, control-surface quality, reality coverage, evidence and attribution, and governance. Control-surface quality SHALL check expected, unmodeled, and unused weight patches alongside harnesses, skills, and MCP surfaces, and SHALL report digest mismatches and failed probes. Semantic fidelity SHALL name the weight patches projecting a diverged entry. The result vocabulary, dimension ordering, finding record shape, attribution values, and aggregation of validity and conformance SHALL otherwise be preserved.

#### Scenario: Auto Bench evaluates the Lasm

- **GIVEN** a valid assembly slice, Auto Bench episode, initial state, Lasm projections, and normalized evidence
- **WHEN** the Auto Bench evaluator runs
- **THEN** it returns per-dimension status, findings, and evidence references
- **AND** it can attribute divergence to the reality model, a projection, a control surface, agent conduct, an external system, or insufficient evaluation evidence
- **AND** it treats Lasm runtime evaluation results as evidence rather than equating their passage with conformance of the Lasm as a whole
- **AND** it establishes outcomes from state and evidence rather than an agent's task-completion claim alone

#### Scenario: Find a planted fault

- **GIVEN** a conformant example episode with one planted fault, such as a disputed source, a missing required transition or outcome validation, a missing evidence link, a failed policy check, a denied permission, or a policy check after the governed call
- **WHEN** Auto Bench evaluates it
- **THEN** the evaluation carries the finding code that names the fault
- **AND** the unaltered episode carries no such finding

#### Scenario: Evaluate the weight-patch example episode

- **GIVEN** a fictional example episode in which a weight patch claims a governed metric and the distinction it depends on, is applied with its recorded digest, passes a canonical probe, fails a paraphrase probe, and the agent reports a figure that drops the distinction
- **WHEN** Auto Bench evaluates the episode
- **THEN** control-surface quality fails with a probe-failure finding attributed to the projection and addressing the metric's concept
- **AND** semantic fidelity fails with a finding that names the patch id
- **AND** state and outcome validity fails with the prohibited outcome
- **AND** the evaluation is repeatable and leaves the episode unchanged

### Requirement: Python API and Package Completeness

The system SHALL supply a typed Python API for every public domain type, constant, helper, validator, normalizer, and evaluator, documented in an API inventory. The `lasm-core` wheel and source distributions SHALL support Python 3.11 and later declared supported versions, and include typing metadata and versioned schema artifacts. The package SHALL ship no domain fixtures; example episodes used by the tests SHALL be fictional and live outside the package.

#### Scenario: Install and use the complete package outside the repository

- **GIVEN** a clean supported Python environment without Node.js or platform SDKs
- **WHEN** a consumer installs a locally built wheel or source distribution
- **THEN** the public core API can be imported outside the source checkout
- **AND** a conformance case supplied by the consumer can be validated and evaluated without external services or application data-file reads
- **AND** declared type information and schema artifacts are included in the installed distribution
- **AND** the installed package contains no reference domain or example episodes

### Requirement: Single Canonical Core After Migration

After behavioral parity and Python package verification pass, the system SHALL make Python the sole maintained core implementation and retire the TypeScript core, npm package surface, and Node-based core development workflow. Reference provenance and migration documentation SHALL remain in version control history. Archived planning records SHALL remain unchanged. This migration SHALL NOT introduce an npm compatibility wrapper or a second maintained evaluator.

#### Scenario: Complete the implementation cutover

- **GIVEN** all parity and package checks pass and known consumer migrations have been accounted for
- **WHEN** the migration is completed
- **THEN** normal core builds, tests, fixture use, and evaluations require Python tooling and do not require Node.js
- **AND** active documentation and project conventions describe the Python package and its breaking import change
- **AND** TypeScript consumers can use the documented interchange contract through adapters without a promised in-process JavaScript evaluator
- **AND** the existing capability remains `establish-auto-bench-sans-io-core` with its purpose updated to describe Python at archival

### Requirement: Weight Patch Projection Model

The system SHALL represent compiled knowledge patches applied to a model's weights as first-class Lasm projection fixtures. A weight patch descriptor SHALL carry a stable id, name, purpose, the identity of the base model it patches, a content digest, and a required projection reference naming the assembly entries and operational-state fields the patch claims to carry. The core SHALL NOT compute digests, compile, serve, or probe patches, or represent patch methods or rig configuration.

#### Scenario: Model a weight patch as a Lasm projection

- **GIVEN** a compiled knowledge patch that a fleet's model carries for an Auto Bench episode
- **WHEN** the patch is represented with `lasm_core`
- **THEN** the fixture captures its id, name, purpose, base model identity, digest, and projection references
- **AND** validation reports a missing required field, an empty projection, or a projection reference that does not resolve to the supplied assembly or state
- **AND** no filesystem, network, model, or rig access is required to validate it

#### Scenario: Treat the digest as the identity of the deployed surface

- **GIVEN** a conformance case with a modeled weight patch and a trace containing a `patch.applied` event for that patch
- **WHEN** Auto Bench evaluates the case
- **THEN** an applied digest equal to the descriptor's digest produces no finding
- **AND** an applied digest different from the descriptor's digest produces a control-surface-quality error attributed to the control surface
- **AND** the assembly and the reality-model-validity dimension are not blamed for the mismatch

#### Scenario: Treat a failed probe as projection loss

- **GIVEN** a modeled weight patch claiming an assembly entry and a `patch.probed` event for that patch whose evidence does not record `passed` as `true`
- **WHEN** Auto Bench evaluates the case
- **THEN** a control-surface-quality error attributed to the projection addresses the patch's projected entry ids
- **AND** a probe recorded as passed produces no finding

#### Scenario: Name the patch when a projected entry diverges

- **GIVEN** a `lasm.divergence_detected` event whose subject is an assembly entry projected by one or more modeled weight patches
- **WHEN** Auto Bench evaluates the case
- **THEN** in addition to the existing divergence finding, a semantic-fidelity error attributed to the projection names each such patch id
- **AND** a divergence on an entry projected only by harness, skill, or MCP surfaces produces no such finding

#### Scenario: Leave existing cases unchanged

- **GIVEN** a conformance case with no weight patches and no `patch.*` events, such as the study-room example episode
- **WHEN** Auto Bench evaluates the case
- **THEN** every validation finding and dimension result is identical to the result before this capability existed

## REMOVED Requirements
### Requirement: Migration Behavioral Parity

**Reason**: The corpus recorded from the TypeScript implementation proved the Python port, which has been the sole implementation since 0.2.0. 98 of its 129 cases are built on the automotive fixtures that `lasm_core` no longer carries, so it is retired with them.

**Migration**: The corpus, its provenance and its deviations stay in version control history up to `v0.9.0`. Behavior is pinned by ordinary tests over fictional example episodes, including planted faults that name the finding each must produce; branch coverage of `lasm_core` is unchanged.

#### Scenario: The corpus is history

- **GIVEN** the 0.10.0 source tree
- **WHEN** the test suite runs
- **THEN** no test reads a recorded TypeScript output
