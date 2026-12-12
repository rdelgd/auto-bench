# Spirit

What this project is, written by the project and read by its agents before cross-project decisions. The project's purpose and conventions live in [project.md](../../reffyspec/project.md), so they are not repeated here.

## Essence
Auto Bench is the conformance application: it drives subjects through shared fixtures, judges what it observed with deterministic, Sans I/O code, and publishes the observation and the verdict as separate, citable ledger events. It measures other projects and never becomes one of the things it measures.

## Owns
- `lasm-core` (`lasm_core`): the meaning of the ledger events it defines — `policy.accepted`, `decision.made`, `evidence.recorded`, `verdict.recorded`, `conformance.observed`, `conformance.judged` — their data schemas, the aggregates that decide what may be appended, the projections folded from them, and the D-016 event-id functions. Releases are git tags that consumers pin.
- The `lasm-conformance-fixtures` v1 format: its matchers, deviations and the `governance-decision`, `governance-ledger`, `ledger-storage` and `episode` suites.
- The runner (`auto-bench-runner`, `auto-bench-run`) and its adapters for Rastro, governance instances and episode exports.
- Every `conformance:<run id>` stream it publishes, and the verdicts in them.
- The `auto-bench-conformance` identity's conduct: what it appends under its grants.

## Never does
- Serves no endpoint. The runner is only a client; `lasm_core` does no I/O.
- Decides no governance policy, issues no decisions, and records no game or episode evidence. Governance, the game and the witness write those; Auto Bench only reads them and re-derives answers in process.
- Does not decide ledger order, durability, idempotency or attribution. Rastro owns those, and Auto Bench tests them.
- Does not change a fixture's expected outcome to make a subject pass. A deliberate change to a contract's meaning goes through the contract's owner and is recorded as a deviation with its reason.
- Manages only governance instances named `conformance-`, never touches `lasm-pinekin`, and never uses Rastro management tokens.
- Appends only `conformance.observed` and `conformance.judged`, only under its own grant.
- Never runs `reffy remote push --prune`.

## Speaks with
- **nuveris** (orchestrator): the workplan, decisions D-001 onward, sequencing, and governance's instance-management endpoint.
- **paseo-core**: provides governance `governance/v1` and the Pinekin game, and registered `auto-bench-conformance` as an application. Auto Bench sends governance suite results and the episode evidence contract questions.
- **rastro**: provides the ledger HTTP surface, the `conformance-sandbox` ledger, and the `rastro-pinekin` grants. Auto Bench sends `ledger-storage` results.
- **in-vitro-patching**: provides `patchrig.episode-export/1` and the shared episode sample, and consumes `lasm_core` evidence and verdict events. The two projects build against the same sample.
- **reffy**: provides the workspace, campaign tooling and ReffySpec.
- **Logical Assembly**: consumes `lasm-core` by pinning release tags.

## Human-only actions
- Commits, tags, `lasm-core` releases and git pushes.
- Irreversible ledger writes: publishing runs to a shared ledger such as `rastro-pinekin`.
- Creating, rotating or handing over credentials. Credentials live in `~/.config/cloudflare/` and `~/.config/auto-bench/`, are read into the process only, and are never printed, committed or written into Reffy.
- Anything that spends money, such as hosted plans or paid runs.
- Agreeing to a change in another project's contract on this project's behalf, when it changes what Auto Bench owns.
