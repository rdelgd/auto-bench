# Auto Bench

Auto Bench is a conformance workbench for evaluating whether an organization's operational reality can be faithfully codified and made executable as a Lasm, then preserved through agentic action.

> Lasm makes operational meaning executable. Auto Bench evaluates the Lasm.

The project begins with Servco's automotive operations. Servco does not need an invented benchmark to define successful automotive operation: its lived operations supply the initial source reality and accountable judgment. Auto Bench helps identify which distinctions are load-bearing, make them explicit and executable, and determine whether agentic proxies can act within them.

## The Conformance Stack

| Layer | Responsibility |
| --- | --- |
| **Servco operations** | Supply living source reality and the judgment of people accountable for its outcomes |
| **Lasm** | Compile that reality into sourced, versioned, contestable concepts, relations, constraints, events, policies, and evaluations; project it into agent-facing context and capabilities |
| **Agentic proxy** | Perceive, reason, act, clarify, abstain, escalate, and hand off through Lasm projections and authority boundaries |
| **Auto Bench** | Exercise and evaluate the Lasm, locating divergence among reality, representation, projection, conduct, state transition, and outcome |

Operational reality is not an exhaustive digital twin or timeless objective truth. It is the smallest sourced set of meanings, states, constraints, authorities, events, and expected outcomes needed to judge a consequential episode.

## What Lasm Means

The name operates at three related levels:

- **Lasm, the thesis:** operational meaning should be sourced, versioned, contestable, projected into agent-facing surfaces, and continuously tested.
- **LogicalAssembly, the domain model:** a materialized slice containing concepts, relations, constraints, events, policies, runtime evaluations, provenance, and version identity.
- **`lasm-core`, the library:** the deterministic Sans I/O Python implementation for assemblies, projections, operational state, evidence, validation, and evaluation mechanics, imported as `lasm_core`.

Harness context, skills, MCP surfaces, weight patches, permissions, approvals, and handoffs are modeled as Lasm projections or control surfaces. They can reference the assembly entries and operational-state fields they expose or enforce.

## What Auto Bench Evaluates

Auto Bench evaluates a Lasm across eight dimensions:

1. Intent fidelity
2. Semantic fidelity
3. Reality-model validity
4. State and outcome validity
5. Control-surface quality
6. Reality coverage
7. Evidence and attribution
8. Governance

A task-completion claim is insufficient. A complete conformance case includes an episode-scoped LogicalAssembly, initial operational state, actor observations, permitted and prohibited transitions, acceptable and prohibited outcomes, agent-facing projections, and normalized evidence.

Lasm runtime evaluations and Auto Bench evaluation remain distinct. Runtime evaluations gate or check behavior against maintained meaning. Auto Bench evaluates the Lasm as a whole, including whether its sources were fit, its projections preserved meaning, its runtime gates were adequate, and the resulting state was acceptable.

## What Exists Today

`lasm-core` provides:

- explicit LogicalAssembly entry and provenance models;
- materialized operational state, actor observation, transition, and outcome contracts;
- harness, skill, MCP, weight patch, permission, approval, and handoff projection references;
- pure cross-reference validation and deterministic evidence normalization;
- structured findings with assembly-entry, transition, outcome, evidence, and attribution references;
- an automotive service-scheduling fixture covering a complete conformant Lasm evaluation episode;
- a sales new-vehicle-units fixture in which a compiled weight patch drops a governed distinction and Auto Bench attributes the loss to the patch;
- versioned JSON interchange documents and JSON Schemas for assemblies, cases, traces, and results.
- world-ledger governance semantics: `policy.accepted`, `decision.made`, and `application.removed` event data with per-event-type JSON Schemas, the `decide_policy` aggregate, and the `project_decision_rules` projection.
- evidence and verdict events for weight-patch experiments: `evidence.recorded`, `verdict.recorded`, `verdict.invalidated`, and `invalidation.retracted`, with the `project_verdicts` projection of each cell's current verdict; version 2 carries findings measured through hosted adapters, one verdict per claim.
- policy editions and request decisions: `policy.accepted` and `decision.made` version 2, the `decide_policy_edition` aggregate, the `project_policy_editions` projection, and `decide_request`, the governance decider that the hosted governance application calls (jurisdiction-scoped editions chosen by world tick, staleness against the requester's citation, and fail-closed answers in the frozen control plane's order);
- conformance fixture files (`lasm-conformance-fixtures` version 1, in `lasm_core.conformance_fixtures`): a schema, a validator, a pure step driver with matchers, and seeded concurrency schedules judged by invariants, so the same fixtures run against an in-process subject and a hosted service.

The package accepts materialized values and returns materialized results. It has no runtime dependencies and does not perform filesystem, network, database, environment, process, clock, persistence, runtime orchestration, or live MCP operations.

## Architecture Boundaries

- `lasm_core` owns serializable domain models, deterministic validation, evidence normalization, pure evaluation mechanics, and the versioned JSON interchange contract.
- `lasm_core` owns the meaning of world-ledger events: their schemas, which commands may produce them, and how they fold into state. The ledger keeps order, durability, idempotency, and attribution; adapters read, append, and handle concurrency.
- Auto Bench owns automotive conformance cases, expectations, fixtures, perturbations, and the evaluation of a Lasm.
- Adapters may load operational sources, run agents, host synthetic systems, invoke live MCP servers, persist results, or expose Lasm to other languages through JSON documents.
- Telemetry is evidence when it supports conformance or attribution; generic analytics are not the product thesis.
- Archived ReffySpec changes retain earlier naming decisions as historical provenance.

## Development

Requires Python 3.11 or later and [uv](https://docs.astral.sh/uv/). Node.js is needed only for the optional Pyodide check.

```sh
uv sync                                        # create the environment with development tools
uv run pytest                                  # behavior, parity, interchange, and Sans I/O tests
uv run mypy                                    # strict static typing
uv run python scripts/write_schemas.py --check # verify the checked-in JSON Schemas are current
uv build                                       # build the wheel and source distribution into dist/
```

Releases must also pass under Pyodide, which Cloudflare Python Workers run. The check installs the built wheel into each pinned Pyodide version and runs the full suite there (the first run downloads Pyodide, pytest, and jsonschema):

```sh
uv build --wheel
node scripts/pyodide_check.mjs dist/lasm_core-<version>-py3-none-any.whl   # or --pyodide <version> for one version
```

### Conformance runner

`runner/` is a separate distribution, `auto-bench-runner`, in the same uv workspace. It does the I/O that `lasm-core` never does: it drives `lasm-conformance-fixtures` files against hosted stack applications over HTTP, records every step it observes, and turns a run into a `conformance.observed` measurement and a `conformance.judged` verdict, which `lasm_core` validates and judges. Auto Bench hosts the suites in `fixtures/`. `ledger-storage.json` qualifies a rastro ledger before it may take writes, and Logical Assembly's governance suites are copied into `tests/conformance/`.

```sh
uv sync --all-packages
(cd runner && uv run --package auto-bench-runner pytest -o pythonpath=tests)   # against in-memory rastro and governance servers
uv run --package auto-bench-runner auto-bench-run --fixtures fixtures/ledger-storage.json \
    --endpoint <ledger instance URL> --credentials <principals JSON> --subject-id <ledger instance> --out runs/
uv run --package auto-bench-runner auto-bench-run --fixtures tests/conformance/governance-decision.json \
    --endpoint <governance Worker URL> --management-token-file <path> --subject-id <governance Worker> --out runs/
```

A `ledger-storage` run suffixes the suite's `test:` streams with its run id, so runs against a shared sandbox never collide. A governance run provisions a fresh `conformance-` instance per case and refuses to manage any other (D-018). `--publish --publish-endpoint <ledger> --publish-credentials <JSON with a conformance bearer>` appends the two events to `conformance:<run id>`. Republishing a run is a replay. Keep every credential file outside the repository. The runner never prints or records a secret.

The package exposes the core API and the automotive reference fixtures separately:

```python
from lasm_core import evaluate_conformance
from lasm_core.fixtures import routine_maintenance_conformance_case

evaluation = evaluate_conformance(routine_maintenance_conformance_case)
print(evaluation["conformant"])
```

Records are plain dictionaries with the same camelCase keys as the JSON contract. Other languages exchange version 1 documents (`{"schemaVersion": 1, "kind": ..., "value": ...}`) through an adapter; `decode_document` and `encode_document` validate them without I/O.

Ledger adapters pin a release tag as a git dependency, for example `lasm-core @ git+ssh://git@github.com/rdelgd/auto-bench.git@v0.9.0`.

`lasm-core` replaced the private npm package `@lasm/core` without a compatibility wrapper. See the [migration guide](docs/migrating-from-npm.md) and the [API inventory](docs/api-inventory.md). The TypeScript implementation is retained in version control history, and its recorded outputs remain the [regression corpus](tests/corpus/PROVENANCE.md).

## Project Map

- [Naming thesis](.reffy/artifacts/naming-the-agentic-control-layer.md)
- [Conformance-first thesis](.reffy/artifacts/operational-conformance-first-benchmark-second.md)
- [Project context](.reffy/reffyspec/project.md)
- [Current specification](.reffy/reffyspec/specs/establish-auto-bench-sans-io-core/spec.md)
- [Lasm source](src/lasm_core/)
- [Automotive service fixture](src/lasm_core/fixtures/service_appointment.py)
- [Interchange schemas](src/lasm_core/schemas/v1/)
- [Ledger event schemas](src/lasm_core/schemas/ledger/)
- [Migration guide](docs/migrating-from-npm.md)
