## Context
D-012 and D-013 (`nuveris:reconstitution-decisions.md`), the Pinekin
permit policy (`nuveris:reconstitution-pinekin-permit-policy.md`), and
`nuveris:reconstitution-msg-nuveris-to-auto-bench-006-decide-request-yes.md`,
which gives the frozen Django `decide` at `lasm-nuveris@ff18f2c`. Logical
Assembly owns the decision contract. This design is sent to nuveris for
confirmation before anything is built.

## Goals / Non-Goals
- Goals: one pure decider for every governance request, the Django
  answers reproduced exactly, and the four-row Pinekin answer table
  reproduced exactly.
- Non-Goals: enforcing `authority` (deferred until standing is modeled,
  D-012), and computing `projectionPosition` (the caller passes it in).

## Decisions
- **Additive, not modified.** Editions get their own aggregate and
  projection. `decide_policy`, `project_decision_rules` and both v1
  schemas stay as they are, so a consumer pinned to 0.6 sees no change.
- **Bindings.** `FIRST_SLICE_BINDINGS` gains `pinekin: (permit.issue,)`.
  An edition's policy ID is `<binding>.<action>.<jurisdiction>`, so
  `pinekin.permit.issue.pinewick-hollow`. That matches D-012's
  `pinekin.permit.issue.<jurisdiction>`. `pinekin` is edition-scoped:
  `decide_policy` (v1) rejects it, and `decide_policy_edition` rejects
  paseo-core.
- **Request actions.** A request names either a bare paseo-core action
  (`application.teardown`, as Django does) or a qualified one
  (`pinekin.permit.issue`). Bare actions resolve to `paseo-core`, which
  keeps today's requests valid.
- **Terms are a small, closed language.** `terms` is
  `{"allowWhen": [<condition>...], "denyReason": "<text>"}`. A condition
  is `{"fact": "<name>", "op": "eq"|"ne"|"lt"|"le"|"gt"|"ge", "value": <json>}`.
  All conditions must hold to allow. Comparisons need matching JSON
  types (bool with `eq`/`ne` only, numbers with any op). The three
  published editions are expressible as written.
- **Facts are a flat map** at `resource.facts`, keyed by the fact names
  in the policy (`applicant.trade_token`). Flat keys avoid any dotted-path
  ambiguity.
- **A missing or mistyped fact fails closed:** `deny`, basis
  `missing-fact`, with a reason naming the fact. The edition is still
  cited.
- **Selection.** The edition is chosen from
  `policy:pinekin.permit.issue.<resource.jurisdiction>`: the last edition
  with `validFrom <= resource.world_tick`. If no stream or edition
  qualifies, the answer is `deny`, `no-rule`.
- **Staleness.** When the request carries `citedPolicy` (the policy event
  the proposer relied on), `stale` is true if it isn't the deciding
  event. If there is no citation, `stale` is omitted.
- **Order of checks matches Django:** unknown action, then unknown or
  inactive application, then no rule, then the rule (or edition) decides.
  Applications in state `active` or `suspended` are known. Anything else,
  including absence, is `unknown-application` (D-014).
- **Reasons.** The Django reason strings are reproduced verbatim,
  including the blank-reason fallback for a deny rule.
- **Basis mapping.** Django reports `rule:<action>`, and `decision.made`
  records `rule`. The governance API decides its own wire form. The
  `governance-decision` fixtures should expect `rule` and record the
  Django form as a reviewed deviation.
- **`decision.made` v2** = v1 plus optional `stale` (bool) and
  `citedPolicy` (`LedgerEventRef`), plus `missing-fact` in its basis
  enum. Paseo-core decisions keep emitting v1 when neither applies, so
  the governance actor emits v2 only for edition decisions.

## Risks / Trade-offs
- A closed term language will need extending for later policies. It is
  versioned with the event schema, so an extension is a new version.

## Reffy Inputs
- reconstitution-auto-bench-conformance-application.md

## Open Questions (sent to nuveris)
- The qualified request action, flat `resource.facts`, the `missing-fact`
  basis and the `citedPolicy` field name.
