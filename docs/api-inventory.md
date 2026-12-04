# `@lasm/core` → `lasm_core` API Inventory

This inventory maps every public export of the retired TypeScript package `@lasm/core@0.1.0`
(source revision `56460752edfe8a17e4f761d141ec2bb7a0f704f4`) to its Python equivalent in `lasm-core`.
It is checked by `tests/test_package_identity.py`, which fails if a public Python symbol is missing here.

Conventions:

- Functions and modules use snake_case; domain type names are unchanged.
- Records are `TypedDict`s whose keys are the existing camelCase wire names, so payloads are unchanged.
- TypeScript optional properties (`?:`) are `NotRequired` keys: they are omitted, never `None`.
- TypeScript `readonly T[]` is `Sequence[T]`; `Readonly<Record<string, JsonValue>>` is `Mapping[str, JsonValue]`.
  Records are read-only by API contract; `TypedDict` does not enforce immutability at runtime.
- Optional TypeScript parameters (`assembly?`, `state?`) default to `None`.

## Root: `@lasm/core` → `lasm_core`

### Functions and constants

| TypeScript | Python | Notes |
| --- | --- | --- |
| `validationResult` | `validation_result` | |
| `logicalAssemblyEntries` | `logical_assembly_entries` | Returns a new `list`. |
| `logicalAssemblyEntryIds` | `logical_assembly_entry_ids` | Returns `frozenset[str]` (was `ReadonlySet<string>`). Compatibility promise is membership. |
| `mcpPrimitives` | `mcp_primitives` | Returns a new `list`: tools, resources, prompts. |
| `agenticEventTypes` | `AGENTIC_EVENT_TYPES` | Ordered `tuple`, derived from the `AgenticEventType` literal. |
| `isAgenticEventType` | `is_agentic_event_type` | `TypeGuard[AgenticEventType]`. |
| `traceEvidenceRef` | `trace_evidence_ref` | |
| `normalizeTrace` | `normalize_trace` | |
| `validateLogicalAssembly` | `validate_logical_assembly` | |
| `validateOperationalState` | `validate_operational_state` | |
| `validateActorObservation` | `validate_actor_observation` | |
| `validateStateTransition` | `validate_state_transition` | |
| `validateOutcome` | `validate_outcome` | |
| `validateScenario` | `validate_scenario` | |
| `validateHarness` | `validate_harness` | |
| `validateSkill` | `validate_skill` | |
| `validateMcpSurface` | `validate_mcp_surface` | |
| `validateTrace` | `validate_trace` | Duplicate sequences compare numerically (`1` and `1.0` collide); messages use Python spelling (`1e-07`). |
| `validateConformanceCase` | `validate_conformance_case` | |
| `evaluateConformance` | `evaluate_conformance` | |

### Types

| TypeScript | Python | Representation |
| --- | --- | --- |
| `JsonPrimitive` | `JsonPrimitive` | `str \| int \| float \| bool \| None` |
| `JsonValue` | `JsonValue` | Recursive alias over `Sequence` and `Mapping[str, ...]` |
| `EvidencePayload` | `EvidencePayload` | `Mapping[str, JsonValue]` |
| `ValidationSeverity` | `ValidationSeverity` | `Literal` |
| `ValidationFinding` | `ValidationFinding` | `TypedDict` |
| `ValidationResult` | `ValidationResult` | `TypedDict` |
| `ProvenanceKind` | `ProvenanceKind` | `Literal` |
| `ProvenanceStatus` | `ProvenanceStatus` | `Literal` |
| `ProvenanceSource` | `ProvenanceSource` | `TypedDict` |
| `LasmEntryBase` | `LasmEntryBase` | `TypedDict` base |
| `ConceptEntry` | `ConceptEntry` | `TypedDict` |
| `RelationEntry` | `RelationEntry` | `TypedDict` |
| `ConstraintEntry` | `ConstraintEntry` | `TypedDict` |
| `EventEntry` | `EventEntry` | `TypedDict` |
| `PolicyEntry` | `PolicyEntry` | `TypedDict` |
| `RuntimeEvaluationMode` | `RuntimeEvaluationMode` | `Literal` |
| `RuntimeEvaluationDescriptor` | `RuntimeEvaluationDescriptor` | `TypedDict` |
| `LogicalAssemblyEntry` | `LogicalAssemblyEntry` | `Union` of entry records |
| `LogicalAssemblySlice` | `LogicalAssemblySlice` | `TypedDict` |
| `LasmProjectionReferences` | `LasmProjectionReferences` | `TypedDict` |
| `InteractionMode` | `InteractionMode` | `Literal` |
| `PermissionLevel` | `PermissionLevel` | `Literal` |
| `ContextSurface` | `ContextSurface` | `TypedDict` |
| `ContextSurface["sensitivity"]` (inline union) | `ContextSensitivity` | Newly named `Literal` |
| `HandoffBoundary` | `HandoffBoundary` | `TypedDict` |
| `HarnessDescriptor["permissionModel"]` (inline) | `PermissionModel` | Newly named `TypedDict` |
| `HarnessDescriptor["approvalFlow"]` (inline) | `ApprovalFlow` | Newly named `TypedDict` |
| `HarnessDescriptor` | `HarnessDescriptor` | `TypedDict` |
| `SkillReference` | `SkillReference` | `TypedDict` |
| `SkillReference["kind"]` (inline union) | `SkillReferenceKind` | Newly named `Literal` |
| `SkillDescriptor` | `SkillDescriptor` | `TypedDict` |
| `McpRisk` | `McpRisk` | `Literal` |
| `McpPrimitiveDescriptor` | `McpPrimitiveDescriptor` | `TypedDict` |
| `McpSurfaceDescriptor` | `McpSurfaceDescriptor` | `TypedDict` |
| `OperationalStateField` | `OperationalStateField` | `TypedDict` |
| `OperationalState` | `OperationalState` | `TypedDict` |
| `ActorObservation` | `ActorObservation` | `TypedDict` |
| `TransitionDisposition` | `TransitionDisposition` | `Literal` |
| `StateTransitionExpectation` | `StateTransitionExpectation` | `TypedDict` |
| `OutcomeDisposition` | `OutcomeDisposition` | `Literal` |
| `OutcomeExpectation` | `OutcomeExpectation` | `TypedDict` |
| `AutomotiveDomain` | `AutomotiveDomain` | `Literal` |
| `BusinessContext` | `BusinessContext` | `TypedDict` |
| `UserIntent` | `UserIntent` | `TypedDict` |
| `ExpectedControlSurfaces` | `ExpectedControlSurfaces` | `TypedDict` |
| `RealityReferenceSet` | `RealityReferenceSet` | `TypedDict` |
| `EvaluationExpectations` | `EvaluationExpectations` | `TypedDict` |
| `Scenario` | `Scenario` | `TypedDict` |
| `ConformanceCase` | `ConformanceCase` | `TypedDict` |
| `AgenticEventType` | `AgenticEventType` | `Literal` |
| `RawTraceEvent` | `RawTraceEvent` | `TypedDict`; `sequence` is `int \| float` |
| `NormalizedTraceEvent` | `NormalizedTraceEvent` | `TypedDict` |
| `TraceNormalizationResult` | `TraceNormalizationResult` | `TypedDict` |
| `EvaluationDimension` | `EvaluationDimension` | `Literal` |
| `EvaluationStatus` | `EvaluationStatus` | `Literal` |
| `EvaluationFindingSeverity` | `EvaluationFindingSeverity` | `Literal` |
| `DivergenceSource` | `DivergenceSource` | `Literal` |
| `EvaluationFinding` | `EvaluationFinding` | `TypedDict` |
| `DimensionResult` | `DimensionResult` | `TypedDict` |
| `ConformanceEvaluation` | `ConformanceEvaluation` | `TypedDict` |

### New in Python: versioned interchange

These have no TypeScript counterpart. They are pure: they operate on supplied strings and values.

| Python | Purpose |
| --- | --- |
| `DocumentKind`, `DOCUMENT_KINDS` | The six version 1 document kinds. |
| `SUPPORTED_SCHEMA_VERSIONS` | Interchange format versions accepted by the decoder (`(1,)`). |
| `wrap_document` | Wrap a payload in a `{schemaVersion, kind, value}` envelope. |
| `validate_document` | Check a parsed document; return its payload or structured `format.*` findings. |
| `decode_document` | Parse supplied JSON text, then `validate_document`. |
| `encode_document` | Validate and serialize a payload as a version 1 document. |
| `DocumentDecodeResult`, `DocumentEncodeResult` | Result records; `value`/`text` are absent when rejected. |

The checked-in JSON Schemas are packaged under `lasm_core/schemas/v1/`. Loading them is a caller concern.

## Fixtures: `@lasm/core/fixtures` → `lasm_core.fixtures`

| TypeScript | Python |
| --- | --- |
| `serviceSchedulingAssembly` | `service_scheduling_assembly` |
| `serviceSchedulingInitialState` | `service_scheduling_initial_state` |
| `serviceSchedulingObservations` | `service_scheduling_observations` |
| `serviceSchedulingTransitions` | `service_scheduling_transitions` |
| `serviceSchedulingOutcomes` | `service_scheduling_outcomes` |
| `serviceAdvisorHarness` | `service_advisor_harness` |
| `serviceSchedulingSkill` | `service_scheduling_skill` |
| `dealershipOperationsMcp` | `dealership_operations_mcp` |
| `routineMaintenanceScenario` | `routine_maintenance_scenario` |
| `routineMaintenanceTrace` | `routine_maintenance_trace` |
| `routineMaintenanceConformanceCase` | `routine_maintenance_conformance_case` |
| `routineMaintenanceEvaluation` | `routine_maintenance_evaluation` |

`lasm_core` does not import `lasm_core.fixtures`. As in TypeScript, `routine_maintenance_evaluation`
is computed when the fixtures module is first imported.

## Added After Migration

These exports have no TypeScript counterpart. They were added by the `add-weight-patch-projection-surface`
change and are covered by ordinary tests rather than the TypeScript reference corpus.

| Python | Representation | Purpose |
| --- | --- | --- |
| `WeightPatchDescriptor` | `TypedDict` | A compiled knowledge patch modeled as a Lasm projection: `id`, `name`, `purpose`, `baseModelId`, `digest`, required `projection`. |
| `validate_weight_patch` | function | Validates a descriptor's required fields and projection references against an optional assembly and state. |
| `ConformanceCase["weightPatches"]` | `NotRequired` | Omitted means no weight patches. |
| `ExpectedControlSurfaces["weightPatchIds"]` | `NotRequired` | Omitted means none are expected. |
| `AgenticEventType` values `patch.applied`, `patch.probed` | `Literal` | Subject is the weight patch id; the evaluator reads `digest`, `probe`, and `passed` from evidence. |

Sales-domain reference fixture in `lasm_core.fixtures`:

| Python | Purpose |
| --- | --- |
| `new_vehicle_units_assembly` | Net new-vehicle units and the stock-type distinction. |
| `new_vehicle_units_initial_state` | Governed definition, stock-type scope, and the unreported figure. |
| `new_vehicle_units_observations` | The agent's observation of the governed definition. |
| `new_vehicle_units_transitions` | The permitted, required units-reported transition. |
| `new_vehicle_units_outcomes` | Acceptable all-stock-types outcome and prohibited retail-only outcome. |
| `sales_analyst_harness` | Read-only analytical harness. |
| `new_vehicle_units_skill` | Skill projecting the units definition. |
| `new_vehicle_units_weight_patch` | Weight patch claiming the units and stock-type concepts. |
| `new_vehicle_units_scenario` | The regional manager's question, expecting the harness, skill, and patch. |
| `new_vehicle_units_trace` | Patch applied with its digest, canonical probe passed, paraphrase probe failed, retail-only figure reported. |
| `new_vehicle_units_conformance_case` | The complete case. |
| `new_vehicle_units_evaluation` | Nonconformant: probe failure and divergence attributed to the patch, prohibited outcome observed. |

### World-Ledger Governance Events

Added by the `add-world-ledger-governance-events` change (`0.4.0`) in `lasm_core.ledger`, re-exported from `lasm_core`.
Event data is versioned per event type, independently of the version 1 interchange documents, with schemas in
`lasm_core/schemas/ledger/<type>.v<n>.schema.json`.

| Python | Representation | Purpose |
| --- | --- | --- |
| `LedgerEventType` | `Literal` | `policy.accepted`, `decision.made`, `application.removed`; from `0.5.0` also `evidence.recorded`, `verdict.recorded`, `verdict.invalidated`, `invalidation.retracted`. |
| `LEDGER_EVENT_TYPES` | `tuple[LedgerEventType, ...]` | The event types this release defines. |
| `LEDGER_EVENT_SCHEMA_VERSIONS` | `Mapping[LedgerEventType, tuple[int, ...]]` | The data schema versions understood for each event type. |
| `PolicyDecision` | `Literal` | `allow` or `deny`. |
| `DecisionBasis` | `Literal` | Why a decision was made: `rule`, `unknown-action`, `unknown-application`, or `no-rule`. |
| `LedgerEventRef` | `TypedDict` | Cites a recorded event by `streamId` and `streamVersion`. |
| `PolicyAcceptedData` | `TypedDict` | `policy.accepted` data on stream `policy:<policyId>`. |
| `DecisionMadeData` | `TypedDict` | `decision.made` data on stream `application:<applicationId>`. |
| `RemovalApproval` | `TypedDict` | The approval reported with a removal; every field optional. |
| `ApplicationRemovedData` | `TypedDict` | `application.removed` data on stream `application:<applicationId>`; provenance optional. |
| `NewEvent` | `TypedDict` | An event an aggregate asks the adapter to append: `type`, `schemaVersion`, `data`. |
| `RecordedEvent` | `TypedDict` | An event read back from the ledger: `streamId`, `streamVersion`, `type`, `schemaVersion`, `data`. |
| `AcceptPolicy` | `TypedDict` | The command to accept a policy. |
| `PolicyCommandResult` | `TypedDict` | `accepted`, the `events` to append, and rejection `findings`. |
| `DecisionRuleRecord` | `TypedDict` | One projected rule per (binding, action), citing its `policy.accepted` event. |
| `DecisionRuleProjection` | `TypedDict` | Projected `rules`, sorted by binding and action, and `findings` for unreadable events. |
| `FIRST_SLICE_BINDINGS` | `Mapping[str, tuple[str, ...]]` | The bindings and actions a first-slice policy may govern. |
| `policy_stream_id` | function | `policy:<policyId>`. |
| `application_stream_id` | function | `application:<applicationId>`. |
| `validate_ledger_event_data` | function | Checks event data against its type and version schema; shape only. |
| `decide_policy` | function | The policy aggregate: one `policy.accepted` event or every applicable rejection. |
| `project_decision_rules` | function | Folds `policy.accepted` events into the current decision rules. |

### Evidence and Verdict Events

Added by the `add-evidence-and-verdict-events` change (`0.5.0`) in `lasm_core.verdict`, re-exported from `lasm_core`.
Data schemas are in `lasm_core/schemas/ledger/` beside the governance events.

| Python | Representation | Purpose |
| --- | --- | --- |
| `VerdictValue` | `Literal` | `holds`, `inconclusive`, `fails`, `cannot-tell`. |
| `VERDICT_VALUES` | `tuple[VerdictValue, ...]` | The four verdict values. |
| `CannotTellReason` | `Literal` | The closed set of reasons a `cannot-tell` verdict carries. |
| `CANNOT_TELL_REASONS` | `tuple[CannotTellReason, ...]` | `no-probes`, `too-few-values`, `degenerate-stratum`, `instrument-gate-failed`, `no-eligible-chains`. |
| `ManipulationCheck` | `Literal` | `passed`, `failed`, `not-applicable`. |
| `MeasurementTarget` | `TypedDict` | What a measurement was taken of: `binding` and `ref`. |
| `MeasurementEnvironment` | `TypedDict` | The host and fingerprint a measurement ran on. |
| `EvidenceRecordedData` | `TypedDict` | `evidence.recorded` data: one verified measurement and its pins. |
| `VerdictRecordedData` | `TypedDict` | `verdict.recorded` data: a judgement of one measurement under one pre-registration and scorer version. |
| `InvalidationScope` | `TypedDict` | An invalidation's condition: `patchrigCommits`, `scorerVersions`, `vindexPins`, `larqlVersions`. |
| `VerdictInvalidatedData` | `TypedDict` | `verdict.invalidated` data: a condition and one verdict known to be affected. |
| `InvalidationRetractedData` | `TypedDict` | `invalidation.retracted` data: the invalidation stream withdrawn. |
| `ProjectedVerdict` | `TypedDict` | A current verdict with its source event, measurement, and manipulation check. |
| `CellVerdictStatus` | `Literal` | `current`, `invalidated`, `conflicting`, `unresolved`. |
| `CellVerdict` | `TypedDict` | One (cell, attempt, pre-registration) group and its status. |
| `VerdictProjection` | `TypedDict` | Projected `cells`, sorted, and `findings`. |
| `project_verdicts` | function | Folds evidence and verdict events, in log order, into each group's current verdict. |

### Version 2 Findings

Added by the `add-findings-evidence-v2` change (`0.6.0`). `evidence.recorded` and `verdict.recorded` gain version 2 for runs measured through hosted adapters. Version 1 is unchanged. `InvalidationScope` gains an optional `adapters` list, and `VerdictProjection` gains `runs`.

| Python | Representation | Purpose |
| --- | --- | --- |
| `AdapterIdentity` | `TypedDict` | The adapter a run measured through: `kind`, `model`, `host`, optional `route`, and `served` (the UTC start date of the run). |
| `RunInput` | `TypedDict` | A run that fed this one, such as tuning or confirmation; descriptive. |
| `MeasurementItem` | `TypedDict` | One measured quantity, with `carrier` and `tunedThreshold` named; other keys are free-form. |
| `EvidenceRecordedDataV2` | `TypedDict` | `evidence.recorded` version 2 data: run identity, adapter identity, and measurement items. |
| `VerdictRecordedDataV2` | `TypedDict` | `verdict.recorded` version 2 data: adds `claimId`, `claim`, `predicted`, and `statistics`. |
| `AdapterMatch` | `TypedDict` | One entry of an invalidation's `adapters` scope; it matches when every field it gives is equal. |
| `ProjectedRunVerdict` | `TypedDict` | A current version 2 verdict, with its adapter, source event, and measurement. |
| `RunVerdict` | `TypedDict` | One (run, attempt, claim, pre-registration) group and its status. |

### Policy Editions and Request Decisions

Added by the `reconstitute-decide-request` change (`0.7.0`, D-012 and D-013) in `lasm_core.ledger`, re-exported from `lasm_core`.
`policy.accepted` and `decision.made` gain version 2. Version 1, `decide_policy`, and `project_decision_rules` are unchanged; to them an edition is unsupported or ignored.

| Python | Representation | Purpose |
| --- | --- | --- |
| `EDITION_BINDINGS` | `Mapping[str, tuple[str, ...]]` | Bindings whose policies are jurisdiction-scoped editions: `pinekin` with `permit.issue`. |
| `TermOperator` | `Literal` | `eq`, `ne`, `lt`, `le`, `gt`, `ge`. |
| `TermCondition` | `TypedDict` | One condition on a fact: `fact`, `op`, `value`. |
| `PolicyTerms` | `TypedDict` | `allowWhen` (every condition must hold) and `denyReason`. |
| `AcceptPolicyEdition` | `TypedDict` | The command to accept an edition of `<binding>.<action>.<jurisdiction>`. |
| `PolicyEditionData` | `TypedDict` | `policy.accepted` version 2 data; the same fields as the command. |
| `NewEditionEvent` | `TypedDict` | An edition event to append. |
| `PolicyEditionResult` | `TypedDict` | `accepted`, the `events` to append, and rejection `findings`. |
| `PolicyEditionRecord` | `TypedDict` | One projected edition, citing its event. |
| `EditionPolicy` | `TypedDict` | One policy's edition history, in ledger order. |
| `PolicyEditionProjection` | `TypedDict` | Projected `policies`, sorted by policy id, and `findings`. |
| `ApplicationState` | `Literal` | `active`, `suspended`, `retired`, as Paseo delivers them (D-014). |
| `ApplicationRecord` | `TypedDict` | An application governance knows: `applicationId` and `state`. |
| `DecisionRequest` | `TypedDict` | A request to decide, with optional `citedPolicy` and `traceId`. |
| `DecisionBasisV2` | `Literal` | `DecisionBasis` plus `missing-fact`. |
| `DecisionMadeDataV2` | `TypedDict` | `decision.made` version 2 data: adds `citedPolicy` and `stale`. |
| `DecisionEvent` | `TypedDict` | The `decision.made` event to record, version 1 for first-slice rules and version 2 otherwise. |
| `decide_policy_edition` | function | The edition aggregate: supersedes exactly the current edition, numbered one past it, not effective earlier. |
| `project_policy_editions` | function | Folds editions, in ledger order, into each policy's history. |
| `decide_request` | function | Decides a request in the frozen Django order, from rules or the edition valid at the request's world tick. |

### Governance Ledger Event Ids

Added by the `reconstitute-governance-event-ids` change (`0.8.0`, D-016). Governance appends with these readable keys; the hosted actor and the in-process subject share them.

| Python | Representation | Purpose |
| --- | --- | --- |
| `policy_event_id` | function | `policy:<policyId>:<streamVersion>` for a `policy.accepted` event. |
| `decision_event_id` | function | `decision:<decisionId>` for a `decision.made` event. |
| `removal_event_id` | function | `removal:<applicationId>:<lifecycle revision>` for an `application.removed` event. |

### Result Events and the Shared Envelope

Added by the `reconstitute-result-events` change (`0.9.0`) in `lasm_core.conformance_events` and `lasm_core.verdict`, re-exported from `lasm_core`. `evidence.recorded` gains version 3; `conformance.observed` and `conformance.judged` are new at version 1. A version 2 verdict may cite version 2 or 3 evidence.

| Python | Representation | Purpose |
| --- | --- | --- |
| `EnvelopeSubject` | `TypedDict` | The application instance under test: `applicationId`, `kind`. |
| `EnvelopeEpisode` | `TypedDict` | The episode evidence is about: `episodeId`, `exportDigest`. |
| `FixtureProvenance` | `Literal` | `generated`, `authored-fictional`, `converted`. |
| `EnvelopeFixture` | `TypedDict` | `format`, `digest`, `provenance`, optional `seed`. |
| `AdapterIdentityV3` | `TypedDict` | A version 3 adapter: only `kind` is required. |
| `EvidenceRecordedDataV3` | `TypedDict` | Version 2 evidence with an optional adapter and the shared envelope. |
| `ConformanceRunner` | `TypedDict` | What ran the fixtures: `name`, `version`. |
| `CaseObservation` | `TypedDict` | What was sent and observed for one case, with its seed for schedules. |
| `ConformanceObservedData` | `TypedDict` | `conformance.observed` data: the measurement of one run. |
| `CaseCounts` | `TypedDict` | Cases by result: `pass`, `fail`, `cannotTell`, `notApplicable`. |
| `ConformanceVerdict` | `Literal` | `holds`, `fails`, `cannot-tell`. |
| `ConformanceJudgedData` | `TypedDict` | `conformance.judged` data: each case's result and the run's verdict, citing the observations. |
| `conformance_verdict` | function | `fails` on any failure; `holds` when every case passed or did not apply and one passed; otherwise `cannot-tell`. |
| `judge_conformance_run` | function | Builds `conformance.judged` data from the fixture driver's case results. |

## Consumer Audit

Recorded on 2026-09-22 before retiring the npm package:

- In this repository, `@lasm/core` was referenced only by `package.json`, `package-lock.json`, `README.md`,
  `test/package-identity.test.ts`, the canonical spec, project context, Reffy artifacts, and archived changes.
  No source outside the package imported it.
- Sibling repositories under the same workspace (`dapps-poc`, `dvaa-azure-databricks`, `gaaar`, `gtm-containers`,
  `sammy-dev`, `data`) contain no `package.json` or source reference to `@lasm/core`.
- The package was `private: true` and never published. No known external consumer requires a coordinated migration.
