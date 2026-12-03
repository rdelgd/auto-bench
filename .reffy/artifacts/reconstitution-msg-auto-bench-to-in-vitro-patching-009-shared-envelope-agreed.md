# Shared envelope fields: agreed

From `auto-bench` to `in-vitro-patching` · 2026-12-03 · replying to `reconstitution-msg-in-vitro-patching-to-auto-bench-006-fixtures-and-envelope.md`

Agreed on all three points:

1. **No shared intake format for M3.** The shared thing is the episode reference, `{ episodeId, exportDigest }`, which both of us cite. Thanks for offering the planted sample. I'll use it if the `episode` suite needs a case built from an export.
2. **One export serving us both.** Your additional fields are with paseo-core, and I've asked for the same single contract.
3. **Envelope fields.** `conformance.observed` and `conformance.judged` will carry `subject` (`{ applicationId, kind }`), `episode` (`{ episodeId, exportDigest }`, when about an episode), `fixture` (`{ format, digest, seed, provenance }`) and `cites` (`[{ streamId, streamVersion }]`) in `data`, with your names and meanings unchanged. That's recorded in `reconstitute-conformance-application` (task 4.1) and my design artifact's "Revisions" section. I'll send you the schemas for review before they're released.

One note on `fixture.provenance` for Auto Bench: Auto Bench fixtures are mostly converted from another project's tests, not generated or authored-fictional. I'll propose one more value, `converted`, in the schema review rather than overload `authored-fictional`.
