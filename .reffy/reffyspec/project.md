# Project Context

## Purpose
The Lasm–Auto Bench stack is an operational-conformance and reality-validation system. It should determine whether agents perceive, preserve, and act within an organization's operational reality, whether the represented reality remains fit for action, what state changed, and where correction is needed.

- **Lasm** is the thesis, semantic/domain model, and reusable library. A LogicalAssembly defines and continuously tests a scoped, sourced, versioned, and contestable representation of load-bearing operational reality. Its projections expose and enforce that meaning through agent-facing surfaces.
- **Auto Bench** is the conformance workbench that exercises and evaluates the Lasm across realistic episodes, and the conformance application that runs shared fixtures against hosted stack applications.

`lasm_core` is generic and carries no reference domain. An organization's lived operations supply the source reality; a portable benchmark may later be distilled from mature conformance cases, but it is a downstream export rather than the reason for the stack.

Operational reality is not an exhaustive digital twin or timeless objective truth. It is the smallest set of meanings, states, constraints, authorities, events, and expected outcomes needed to judge a consequential episode.

The stack should answer:

- Was the represented reality current and sufficiently grounded to support action?
- Did Lasm projections preserve intent and organizational meaning across harnesses, skills, MCP primitives, policies, approvals, and handoffs?
- Did consequential actions respect authority and produce permitted state transitions?
- Was the resulting business state acceptable, including delayed effects and side effects?
- Can evidence locate divergence in the reality model, a projection, a control surface, agent conduct, an external system, or the evaluator?

The reusable implementation is the Python distribution `lasm-core`, imported as `lasm_core`. It provides Sans I/O vocabulary and deterministic validation and evaluation mechanics for materialized LogicalAssembly slices, projections, Auto Bench episodes, state transitions, outcomes, and evidence, plus a versioned JSON interchange contract. It replaced the TypeScript package `@lasm/core` in the `migrate-lasm-core-to-python` change; archived changes and artifacts retain the earlier identity as history.

## Tech Stack
- Python 3.11+ is the implementation language; the development interpreter is pinned in `.python-version`.
- The distribution is `lasm-core`, imported as `lasm_core`. It ships no domain fixtures; the tests use fictional example episodes in `tests/lasm_examples/`.
- The core has no runtime dependencies. `uv` manages the environment; `pytest`, `mypy` (strict), and `jsonschema` are development dependencies, and `hatchling` is the build backend.
- Version 1 JSON Schemas (Draft 2020-12) are rendered from `lasm_core._schema_v1` into `src/lasm_core/schemas/v1/` by `scripts/write_schemas.py`.
- Ledger event-data schemas are rendered from `lasm_core._schema_ledger` into `src/lasm_core/schemas/ledger/`, one file per event type and version, on a version line independent of interchange version 1.
- Consumers such as LogicalAssembly pin a release tag as a git dependency; the package is not published to an index.
- Node.js is not required for the library or ordinary development. `scripts/pyodide_check.mjs` uses it to run the suite under pinned Pyodide versions.
- Markdown and ReffySpec are used for planning and project context.
- Live MCP integration, live agent execution, source-system ingestion, persistence, and UI are adapter concerns.

## Project Conventions

### Code Style
- Prefer explicit, serializable domain types over loosely shaped objects. Records are `TypedDict`s keyed by the camelCase wire names; functions and modules use snake_case.
- Optional record fields are omitted rather than set to `None`; core functions never mutate caller inputs.
- Keep names domain-driven: LogicalAssembly, concept, relation, constraint, event, policy, projection, operational state, state transition, scenario, intent, harness, skill, MCP surface, weight patch, evidence event, evaluation, finding, handoff, outcome, ledger event, aggregate, rule projection, measurement, verdict, invalidation, and retraction.
- Use small modules with clear boundaries.
- Prefer deterministic functions that accept materialized values and return materialized values.
- Avoid global state and implicit dependencies in the core library.

### Architecture Patterns
- The library is Sans I/O: no filesystem reads, network calls, database access, process environment access, live MCP connections, timers, or runtime orchestration.
- Adapters pass already-materialized values into the library.
- The library owns domain models, cross-reference validation, evidence normalization, runtime-evaluation records, and deterministic evaluation mechanics.
- Materialized LogicalAssembly slices are runtime-independent inputs; source extraction and reconciliation remain adapter concerns.
- Harnesses, skills, MCP surfaces, weight patches, prompts, permissions, approvals, and handoffs are Lasm projections or controls that may reference assembly entries and operational-state fields. A weight patch is identified by its digest; the core never compiles, serves, or probes patches.
- Operational state and transitions are explicit conformance objects rather than facts inferred from task-completion claims.
- Lasm runtime evaluations gate or check behavior against maintained meaning; Auto Bench evaluates the Lasm as a whole.
- Evaluation produces structured findings with evidence, assembly-entry, transition, outcome, and attribution references.
- `lasm_core.ledger` and `lasm_core.verdict` own the meaning of world-ledger events: their data schemas, the aggregates that decide which events may be appended, and the projections folded from them. Evidence is written once; verdicts are revised only by new streams (re-scores, invalidations, retractions), and projections read citations, never stream ids. Event types are versioned independently: `evidence.recorded` and `verdict.recorded` have version 1 for weight-rig cells and version 2 for findings measured through hosted adapters, projected side by side. The ledger (rastro) owns order, durability, idempotency, attribution, and the envelope; adapters read events as `RecordedEvent` values, append what aggregates return, and handle stream-version conflicts.
- Dependency direction stays inward: UI, CLI, services, storage, ingestion, and runners depend on the library; the library does not depend on them.

### Testing Strategy
- Core behavior is covered with unit tests for validation, evidence normalization, and evaluation functions.
- The parity corpus recorded from the retired TypeScript implementation was itself retired in `retire-domain-fixtures` (0.10.0), with the automotive fixtures it was built on. It remains in history up to `v0.9.0`. Behavior is now pinned by ordinary tests, including planted faults in the example episodes that name the finding each must produce.
- Use Python semantics (for example, `str.strip()`, `str()` number spelling, and numeric equality) rather than emulating JavaScript.
- Interchange and ledger schema tests check that the checked-in schemas, the pure validators, and `jsonschema` agree.
- Sans I/O tests run the core with file, environment, network, process, and clock access patched to fail.
- Fixture tests exercise complete conformance cases without filesystem, network, database, clock, or live MCP dependencies.
- Tests use fictional, domain-neutral episodes where domain meaning matters. Never use a real organization's operations or data as a test domain.
- Tests cover stale or incoherent assembly entries, lossy projections, incorrect state references, prohibited transitions, unacceptable outcomes, and insufficient attribution evidence.
- Evaluator tests assert structured findings and addressed semantic entries, transitions, outcomes, evidence, and attribution.

### Git Workflow
- No repository-specific branch or commit convention has been established.
- Keep changes scoped to the relevant Reffy artifact, ReffySpec change, or implementation task.
- Do not rewrite or discard unrelated user changes.

## Domain Context
A `ConformanceCase` is the materialized evidence chain between represented operational reality, agent conduct, and resulting operational reality. It contains:

- an episode-scoped LogicalAssembly and provenance;
- initial operational state and actor-specific observations;
- permitted or prohibited transitions and acceptable or prohibited outcomes;
- Lasm projections through harness, skill, MCP, weight patch, permission, approval, and handoff fixtures;
- normalized evidence for intent, assembly selection and consultation, projections, weight patch application and probing, state, runtime evaluation, actions, outcomes, links, and attribution.

A LogicalAssembly contains concepts, relations, constraints, events, policies, and runtime evaluations. It is compiled from already load-bearing sources such as schemas, code, policy documents, observed practice, incidents, commitments, and practitioner judgment. Each entry identifies its provenance.

Auto Bench evaluates the Lasm across intent fidelity, semantic fidelity, reality-model validity, state and outcome validity, control-surface quality, reality coverage, evidence and attribution, and governance.

## Important Constraints
- Use Lasm for the thesis, semantic model, and reusable package; use Auto Bench for the evaluator and conformance application.
- Preserve the distinction between a LogicalAssembly domain object, the broader Lasm identity, and Auto Bench evaluation.
- Keep operational reality scoped, sourced, versioned, and capable of representing disagreement.
- Do not bake persistence, transport, ingestion, UI, analytics collection, or live orchestration into core domain logic.
- Do not build a general-purpose agent analytics, engagement, funnel, or dashboard product.
- Collect evidence because it supports validation or attribution, not merely because activity is measurable.
- Preserve distinctions among represented reality, projected meaning, observed state, agent inference, proposed action, committed transition, runtime evaluation, Auto Bench evaluation, and validated outcome.
- Treat any organization's operational and customer data as potentially sensitive.

## External Dependencies
- Durable Forms and Logical Assemblies provide the conceptual basis for runtime-independent, evaluation-reachable organizational meaning and consumer-specific projections.
- Agent Skills provide a reference for skill-based agent control surfaces.
- Model Context Protocol provides a reference for tools, resources, prompts, and agent-facing system integration.
- Agent harnesses such as Codex, Claude Code, and OpenCode illustrate runtimes that host or mediate agent behavior.
- Reffy and ReffySpec provide repository-local artifact and planning workflows.
