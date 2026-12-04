## Context
in-vitro-patching message 011 specified `evidence.recorded` v3 field by field, and
patchrig's `src/witness/events.rs` (in-vitro-patching `124e140`) builds it. The
envelope was agreed in auto-bench message 009.

## Decisions
- **The envelope is defined once** (`EnvelopeSubject`, `EnvelopeEpisode`,
  `EnvelopeFixture`) and referenced by all three events.
- **`fixture.seed` is optional.** That's one departure from message 011's table:
  a deterministic check, or a conformance run whose cases have no schedule, has no
  seed. Patchrig, which always has one, keeps sending it.
- **`fixture.provenance` adds `converted`,** for fixtures converted from another
  project's tests, as proposed in auto-bench message 009.
- **Observations stay raw.** A `CaseObservation` holds the steps as the runner saw
  them (open JSON objects), so the measurement isn't pre-judged. The judgement is a
  separate event that cites it.
- **The run verdict** reuses the verdict vocabulary: `fails` if any case failed;
  `holds` if every case passed or did not apply and at least one passed; otherwise
  `cannot-tell`. `inconclusive` doesn't arise in a conformance run.
- **Citing across versions:** a v2 verdict may cite v2 or v3 evidence, and v1 only
  v1. Both places in `project_verdicts` that compare versions use one table.

## Risks / Trade-offs
- An adapter match in `verdict.invalidated` v1 requires `model` and `host`. Evidence
  whose v3 adapter is only `{kind}` can't be invalidated by kind alone. Relaxing
  that is a `verdict.invalidated` v2, left for when patchrig needs it.

## Reffy Inputs
- reconstitution-auto-bench-conformance-application.md
