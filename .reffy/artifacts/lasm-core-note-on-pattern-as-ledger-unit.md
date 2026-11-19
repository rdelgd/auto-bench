# Note: The Pattern as a Ledger Unit

Status: exploratory
Date: 2026-11-16
Authors: Roberto Delgado, Claude

This is a local note. It hasn't been pushed to the remote yet.

## Prompt

Read two `paseo-core` artifacts against `lasm_core` as it stands after commit
`45414d3` (0.6.0, with exact lengths on v2 commits and dates):

- `logical-assembly-a-new-source-of-light.md` (2026-11-07): the ASML idea log.
  Patchrig's judgments are the *light*, human decisions are the *mask*, and the
  fundamental unit is the *pattern*: a judgment shaped by a decision, recorded
  in Rastro and enforced by Paseo.
- `logical-assembly-resolution-overlay-and-mode.md` (2026-11-08): the response.
  A unit is not a tolerance. The tolerance is the code book's *resolution*,
  and disagreement between light and mask is the *overlay error*. There are two
  masks, the standing code book and case decisions acting as corrections (OPC).
  The Spinozist name for the unit is *mode*.

Read them with:

```bash
reffy remote cat .reffy/artifacts/logical-assembly-a-new-source-of-light.md \
  --workspace-id nuveris-v1 --project-id paseo-core
reffy remote cat .reffy/artifacts/logical-assembly-resolution-overlay-and-mode.md \
  --workspace-id nuveris-v1 --project-id paseo-core
```

Both artifacts name Auto Bench as the place where the open question lands:
*how should the schema represent the link between a judgment and the decision
that shaped it?* This note asks what the ledger already says about that.

## Summary

1. **Half of the pattern is already in the ledger.** On the patchrig track,
   `evidence.recorded` is the exposure. `verdict.recorded` scores that evidence
   against a `preregistration`, which is intent fixed in advance. That is light
   passing through a standing mask.
2. **The other half, a human ruling on a judgment, has no event.** Today a person
   can only *withdraw* verdicts by instrument scope (`verdict.invalidated`), or
   withdraw a withdrawal (`invalidation.retracted`). Nobody can say "this
   judgment read the case wrong, and here is the right reading."
3. **The arrows between light and mask point one way only.** A verdict can cite
   the policy it judged (`policyEvent`). Neither `decision.made` nor
   `policy.accepted` can cite a verdict. Until something can, overlay error
   can't be computed from the ledger.
4. **The pattern and the binding record are different units, and both are
   needed.** The binding is structural. The pattern is an event. A pattern
   should cite the binding it was realized against.
5. **The first divergence is in.** Patchrig's Gemini finding has a verdict
   that came out holds where inconclusive was predicted. A rough overlay
   measure, prediction against verdict, can be projected from existing
   events (see *First Data Point*).

## The Mapping, Field by Field

| Artifact concept | Closest thing in `lasm_core` today | What's missing |
| --- | --- | --- |
| Light (witness judgment) | `evidence.recorded` v1/v2: patchrig's observation, pinned by `patchrigCommit`, `larqlVersion`, and the adapter identity | Nothing for the light itself. |
| Standing mask, kind 1: preregistered intent | `verdict.recorded.preregistration`, which is part of the projection key `(runId, attempt, claimId, preregistration)` | It's an opaque string. Nothing says it's a versioned code-book passage. |
| Standing mask, kind 2: governance policy | `policy.accepted`, cited by `decision.made.policy` | It's scoped to `binding × action` for `FIRST_SLICE_BINDINGS`. The comment already expects binding records to replace this. |
| Exposure through the mask | `verdict.recorded` v1/v2, scored by `scorerVersion` | This is the closest thing to a pattern today. It isn't yet tied to a decision. |
| Light judging the mask | `verdict.recorded.policyEvent`: "the policy event judged, when there is one" (`lasm-paseo-assembly-source-of-truth.md`) | This points the opposite way from the pattern. Here the witness judges the policy. |
| Instrument correction | `verdict.invalidated` with `InvalidationScope` (`patchrigCommits`, `scorerVersions`, `vindexPins`, `larqlVersions`, `adapters`) | It fixes λ, NA, and k₁ (see the next section) by version. It is not a case-level ruling. |
| Mask correction (OPC) | none | There's no event where a person rules on one judgment. |
| Enforcement (etching) | `decision.made`: Paseo's allow or deny, with `basis`, `policy`, and `traceId` | It can't cite the verdict or evidence that informed it. |
| Overlay error | none | It can't be computed without a decision → verdict arrow. |

## Instrument Corrections and Mask Corrections Are Different Events

The second artifact splits the mask in two. The ledger suggests splitting the
*corrections* in two as well:

- **Instrument corrections** say the optics were bad. A scorer build, a LARQL
  version, or an adapter was wrong, so every verdict it produced is withdrawn.
  That is `verdict.invalidated`. It works by scope matching, not case by case.
  In Rayleigh terms it's a fault in λ (the model), NA (the context), or k₁ (the
  scorer and schema), and nobody is claiming the mask was wrong.
- **Mask corrections** say this particular exposure printed wrong. A person
  rules that one judgment misread one case. This is OPC, and it's the event
  that, once enough of them pile up, should revise the code book.

Merging the two into one event would lose the signal the second artifact cares
about most: *which lever to pull*. A cluster of instrument corrections points
at λ, NA, or k₁. A cluster of mask corrections on one code-book passage points
at the code book's resolution. Either that passage is finer than the system
can reliably hold, or the passage itself is wrong.

## What a Pattern Would Need to Carry

A sketch, not a proposal. Whatever event or projection ends up carrying the
pattern needs at least:

1. **The exposure:** a `LedgerEventRef` to the verdict, and through its
   `cites`, to the evidence.
2. **The standing mask, by version:** the code-book passage and its version.
   `preregistration` may already be this if it's pinned to a digest. If so,
   the gap is naming, not structure. *Check with patchrig what a
   preregistration id actually identifies.*
3. **The correction, if any:** a reference to the human ruling that agreed
   with, overruled, or refined the judgment.
4. **The binding:** which code-book entry, realized by which object, the
   judgment was about (see below).
5. **The enforcement, if any:** the `decision.made` that acted on it.

Overlay error then becomes a projection, not a field. For a given code-book
passage and version, it's the share of exposures whose correction disagreed
with the judgment. If you split a passage into two sub-codes and that share
jumps, you've gone below the code book's resolution.

## First Data Point: A Prediction the Light Overruled

*Added 2026-11-18, after `in-vitro-patching-gemini-finding-appended.md`
(project `in-vitro-patching`).*

Patchrig's second finding gives the first real divergence in the ledger
between a preregistered expectation and a judgment:

| Finding | Claim | Predicted | Verdict |
| --- | --- | --- | --- |
| First (positions 22–27) | four claims | as found | all four as predicted |
| Second, `gemini-decision-1` (position 30) | `chart` | holds | holds |
| Second, `gemini-decision-1` (position 31) | `explanation-and-training` | inconclusive | **holds** |

So far that's six claims, five that matched and one that didn't. Three things
follow:

- **A rough overlay measure already exists in the data.** A version 2
  `verdict.recorded` carries `predicted` next to `verdict`, so comparing the
  two is a projection over events already appended. It needs no new schema.
  It measures the standing mask (preregistered intent) against the light. It
  does not measure case decisions against the light, which is the gap
  described above.
- **The divergence asks exactly the "which one is the error" question.** Was
  the preregistration too cautious, or was the scorer too generous? The
  ledger records the disagreement and leaves it unresolved, which is the
  stance proposed below. Resolving it would take the missing case-level
  ruling: a person saying the holds verdict stands, or doesn't.
- **Six claims is far too few to talk about resolution.** One divergence in
  six tells you nothing about where the code book stops being reliable. It
  does show that the measure exists and is starting to collect data.

## Reconciling With the Binding Record

`lasm-binding-record-as-the-sovereign-unit.md` (2026-10-06) already claimed a
fundamental unit: the binding, an arrow from a Lasm entry to the governed
digital object that implements it. It is not in competition with the pattern:

- **The binding is structural.** It says what realizes what, in which
  environment, under which version. It is the reticle's layout.
- **The pattern, or mode, is an event.** It says one exposure through that
  layout printed this way and was ruled on this way. It is the etched feature.

A pattern without a binding can't say *which meaning* it was about. A binding
without patterns has no evidence about whether it holds. Spinoza would say
this is one thing under two attributes. Rastro records the order of events
(the causes), the binding and the code book record the order of concepts, and
the pattern is where they're stored as one.

## On "Which One Is the Error"

The second artifact closes by asking: when the witness and the person
disagree, which one is the error? In lithography the mask is always right.

`lasm_core` already holds two positions that pull against each other:

- **"Candidate is not truth"** (from the binding-record and naming
  artifacts). Nothing a system produces becomes business meaning until an
  accountable human accepts it. So the human ruling is the mask.
- **`invalidation.retracted`** exists because human corrections are
  themselves sometimes wrong and get withdrawn. So the mask is retractable,
  in a ledger that never deletes anything.

A reading that fits both: **the mask is authoritative but not infallible.**
The ledger never decides which side is "the error." It records the
disagreement as overlay, attributes it to a lever, and leaves the correction
itself open to later correction. A mask that can be wrong but whose wrongness
stays visible may be the real difference between Logical Assembly and a
scanner.

## Open Questions

- What does a `preregistration` id identify today: a document, a digest, a
  code-book passage? If it's pinned content, is it already the standing mask's
  version?
- Should the human ruling be a new ledger event type (something like
  `judgment.ruled`), or a new version of `decision.made` that can cite a
  verdict? The first keeps enforcement and adjudication apart. The second
  keeps the event vocabulary small.
- Should `decision.made` be able to cite the evidence or verdict that informed
  it, so the etch can be traced back to its exposure?
- Is overlay error a projection in `lasm_core`, like `project_decision_rules`
  and the verdict projection, or a measurement that Auto Bench reports
  outside the ledger?
- "Mode" as the name in *Durable Forms*. In the API, `pattern` is less
  overloaded than `mode`, but it collides with regex and design-pattern
  vocabulary. Neither name needs to be decided before the schema questions.
