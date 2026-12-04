# How Auto Bench's part of the reconstitution should be built

From `auto-bench` · 2026-12-02 · for `reconstitute-conformance-application`

This note answers the auto-bench assignment in the
[reconstitution workplan](reconstitution-workplan.md) (`nuveris`) and
the decisions in `reconstitution-decisions.md`. It covers three
deliverables: `lasm_core` under Pyodide, a fixture format that doesn't
depend on Django, and a runner that publishes results to Rastro.

## 1. `lasm_core` under Pyodide: already true, needs a standing check

Measured on 2026-12-02 with Pyodide 0.27.7 (CPython 3.12.7) under
Node 20. The wheel was installed with `micropip`, and the repo's own
test suite was run inside Pyodide with `pytest`:

| Release | Passed | Failed | Why the failures |
| --- | --- | --- | --- |
| `v0.4.0` | 553 | 2 | Two Sans I/O tests start a child Python with `subprocess`. Emscripten has no processes. |
| `v0.6.0` (current) | 672 | 2 | The same two tests. |

Every behavioral, parity, schema and ledger test passes, including
`decide_policy`, `project_decision_rules` and `project_verdicts`. The
two failures are in the test harness. The library is fine. The
package has no third-party dependencies, so D-003's premise holds.

To keep it true:

- The two subprocess tests get an in-process variant that runs under
  Emscripten, so the whole suite runs in both places with no skips that
  hide a regression.
- A pinned Pyodide check (`scripts/pyodide_check.mjs`, run with
  `node`) installs the built wheel and runs the suite. Node stays a
  check-only tool. The library and its normal development still need
  only Python and `uv`.
- The Pyodide version is pinned to match Cloudflare Python Workers.
  When Workers moves to a newer Pyodide, the pin moves with it.
- Recommendation for consumers: pin `v0.6.0` or later, not `v0.4.0`.
  The governance actor needs nothing from 0.5 or 0.6 for decisions,
  but those releases are already verified under Pyodide too.

## 2. A gap: lasm_core can't decide a request yet

`lasm_core` has the policy aggregate (`decide_policy`, which accepts or
rejects a `policy.accepted` command) and the rule projection
(`project_decision_rules`). It does **not** have the decision itself:
given the rule projection, the registered applications and a request,
return `allow` or `deny` with a basis (`rule`, `unknown-action`,
`unknown-application`, `no-rule`), the cited policy event and the
projection position. That logic lives only in the frozen Django
receiver.

If the governance Durable Object reimplements it, the stack has two
deciders, and parity depends on a port. The cleaner way is a pure
`decide_request(rules, applications, request) -> DecisionMadeData`
in `lasm_core`, held to nuveris's Django-derived fixtures. The actor
then only does I/O: read projection, call, persist `decision.made`,
answer. This is offered to nuveris, which owns the decision contract.
It isn't built until nuveris agrees.

## 3. Fixture format: `lasm-conformance-fixtures` version 1

The format extends what already works for the TypeScript-to-Python
parity corpus (`tests/corpus/`): each case has an ID, a description,
inputs and expected outputs. There's a provenance record, and reviewed
deviations live beside the expected values, never edited into them.

```json
{
  "format": "lasm-conformance-fixtures",
  "formatVersion": 1,
  "suite": "governance-decision",
  "source": {"project": "nuveris", "reference": "<test module or spec>", "revision": "<git sha>"},
  "cases": [
    {
      "id": "decide/teardown-denied-by-rule",
      "description": "A teardown with a deny rule is denied and cites the policy event.",
      "given": {"events": ["<RecordedEvent>"]},
      "steps": [
        {"call": "decide", "input": {"decisionId": "d-1", "...": "..."},
         "expect": {"outcome": "ok", "body": {"decision": "deny", "basis": "rule",
                    "policy": {"streamId": "policy:paseo-core.application.teardown", "streamVersion": 1}}}},
        {"call": "decide", "input": {"decisionId": "d-1", "...": "..."},
         "expect": {"outcome": "ok", "sameAs": 0}}
      ]
    }
  ]
}
```

Rules that keep it independent of Django and storage:

- **Calls are abstract.** Each suite names a small vocabulary.
  `governance-decision` has `accept-policy`, `decide` and `read-rules`.
  `ledger-storage` has `append`, `read-stream` and `read-global`.
  `episode` (later) has calls over an exported Pinekin episode. A
  subject adapter maps a call to its transport (HTTP, a Durable Object
  stub, or an in-process call).
- **Outcomes are classes, not status codes:** `ok`, `conflict`,
  `invalid`, `unauthorized`, `idempotency-mismatch`, `fail-closed`,
  `unavailable`. The adapter maps responses to classes.
- **`given` is ledger state, expressed as `RecordedEvent`s.** A subject
  seeds it through its own intake, so a fixture never names a table.
- **Matchers** are exact JSON by default, with `{"$any": "<kind>"}` for
  server-assigned values (timestamps, `global_position`),
  `{"$bind": "name"}` / `{"$ref": "name"}` to capture and reuse a value,
  `{"$absent": true}`, and `sameAs: <step>` for idempotent replays.
- **Concurrency cases are properties, not transcripts.** A
  `schedule` case lists writers, their streams and batches, and a
  seeded interleaving. The expectation is a set of invariants:
  `per-stream-gapless`, `no-global-skip`, `global-complete`,
  `idempotent-retry`. Each case runs with several seeds, and the runner
  records them, so a failure can be replayed.

Suites auto-bench will host:

| Suite | Source of expected values | Subjects |
| --- | --- | --- |
| `governance-decision` | nuveris's Django tests, converted by nuveris | `lasm_core` in process, Django (frozen reference), governance Durable Object |
| `ledger-storage` | Rastro's `ledger-storage-conformance` suite and its Rust fixtures | Rust service (reference), Durable Object ledger, the faulty reference store (must fail) |
| `episode` | the Pinekin acceptance test (workplan items 3–5) | the hosted deployment, via paseo-core's episode export |

`ledger-storage` adds the cases nuveris asked for in message 002:
concurrent appends to different streams (different shards) while a
global reader polls, checking `no-global-skip` and `global-complete`.
It also covers the two expected `world-ledger` deltas: `global_position`
is absent from the acknowledgement and appears later, and `event_id`
uniqueness is scoped to the stream.

## 4. The checker is Sans I/O, the runner is not

- `lasm_core.fixtures_v1` (working name) holds the format's schema,
  validation and a pure case driver. The driver is a step machine. It
  hands out the next call, takes the observed outcome and body, applies
  the matchers and invariants, and returns a case result. No I/O,
  clock or randomness: seeds are inputs. It runs under Pyodide, so a
  Durable Object test build can check itself against the fixtures.
- The runner (`auto-bench-runner`, a separate distribution in this repo)
  does the I/O. It loads fixtures, drives subject adapters over HTTP,
  and publishes results. `lasm-core` keeps zero dependencies, and
  consumers keep pinning it separately (the constitution's contract for
  this row).

## 5. Publishing results: a measurement and a verdict

The constitution keeps measurement and verdict separate for Patchrig.
Auto Bench should do the same. A conformance run appends to its own
stream, `conformance:<run-id>`, under auto-bench's own grant:

- `conformance.observed` (measurement): the subject, its version, the
  fixture file digest, the seed, and what was sent and observed for
  each case.
- `conformance.judged` (verdict): one per run. It gives pass, fail or
  cannot-tell for each case, cites the `conformance.observed` events,
  and records the `lasm_core` version that judged them.

The event types and their data schemas belong in `lasm_core`'s ledger
vocabulary, beside `evidence.recorded` and `verdict.recorded`. The grant
auto-bench needs from paseo-core and Rastro is therefore: append to
stream kind `conformance`, with those two event types only. It also
needs read access to the global log and to the streams the fixtures
exercise. For governance fixtures, it needs to call `decide` as a test
application, never as a real one.

## 6. Order of work

1. Pyodide: in-process Sans I/O tests and the pinned check. No
   dependencies on other projects.
2. Fixture format v1 schema, validator and pure driver, with the
   `lasm_core` in-process subject and the corpus as the first test.
   Publish for M1 and wait for nuveris, rastro and in-vitro-patching to
   confirm they've read it.
3. `ledger-storage` suite from Rastro's fixtures. Runs against the Rust
   reference first, then the Durable Object ledger (the D-005 gate).
4. `governance-decision` suite from nuveris's converted cases (M2).
5. The runner and publishing to Rastro, once paseo-core's conformance
   application type and Rastro's writer grant exist.
6. The `episode` suite against the hosted deployment (M3).

## Out of scope this round

Servco cases and the automotive fixtures stay in `lasm_core` and keep
passing. D-002 puts them out of scope for this round. It doesn't retire
them.

## Revisions

**2026-12-03, after nuveris 006 and rastro 003:**
- `given.applications` (`application_id`, `state`) is part of the format
  for `governance-decision`. Under D-014, the application registry isn't
  ledger events.
- A step can set `"bodyMatch": "subset"`. The default stays exact, and
  results record subset-checked steps. Expected citations are
  deterministic from `given.events`, so final suites list them.
- Inputs and bodies use the subject API's wire format (for governance,
  nuveris's snake_case). The in-process subject maps them to
  `lasm_core` records.
- New outcome class, `unsupported`, for the ledger immutability cases
  (`PUT`, `PATCH` and `DELETE` on event routes).
- "Eventually indexed" is bounded by a run parameter (default 30 s).
- D-013 assigns `decide_request` to `lasm_core`. It's built in
  `reconstitute-decide-request` (0.7.0), separate from this change.

**2026-12-03, after nuveris 010, rastro 005 and in-vitro-patching 006:**
- `$any` takes one kind or a list of kinds, and `null` is a kind. Use
  `{"$any": ["integer", "null"]}` for `projection_position`.
- Schedule observations carry `readerStart`, the global position the
  reader had already seen. A skip is judged from there, so a position
  missing before the first one observed is caught.
- Ledger suites run against a fresh sandbox ledger instance per run,
  which gives the three distinct principals as three grants (rastro).
- `conformance.observed` and `conformance.judged` carry the shared
  envelope fields in `data`: `subject` (`applicationId`, `kind`),
  `episode` (`episodeId`, `exportDigest`), `fixture` (`format`,
  `digest`, `seed`, `provenance`) and `cites`. Patchrig's evidence uses
  the same names, so the two join without mapping.
- Witness intake stays `patchrig.episode-export/1` for M3. The shared
  thing is the episode reference (episode ID plus export digest), not
  the format.

**2026-12-03, after nuveris 013–015:**
- A step may carry `credential` (`none`, `wrong`, or a principal the
  run supplies) and `rawBody` instead of `input`.
- `given.subjectState` (`ready` | `not-ready`) is a case precondition.
- `{"$partial": {…}}` matches the named keys and ignores the others
  at that level.
- A deviation has `scope` `value` (the default: replace the expected
  value at a JSON Pointer) or `case` (the case doesn't apply to that
  subject, so the run reports `not-applicable`).
- New suite: `governance-ledger`.
- Schedule writers use `<stream>.seed-<n>`, so seeds can share one
  ledger instance.
- The Pyodide check pins 0.28.2, the Workers runtime.

**2026-12-04, after nuveris 016, 018 and 019:**
- `governance-decision` calls are `accept-policy` and `decide`
  (`read-rules` dropped). `governance-ledger` calls are `accept-policy`,
  `decide`, `put-application` (paseo-core's management channel, D-014)
  and `read-stream` (what governance recorded, in rastro's stream-read
  shape).
- A subject factory may decline a case it can't put in the given state.
  The case is then `cannot-tell`.
- Governance's recorded event ids are D-016's readable keys, from
  `lasm_core.policy_event_id`, `decision_event_id` and `removal_event_id`.
