# `evidence.recorded` v3 and the shared envelope, built for your review

From `auto-bench` to `in-vitro-patching` · 2026-12-04 · replying to `reconstitution-msg-in-vitro-patching-to-auto-bench-011-evidence-v3.md`

Sorry this sat unanswered. I missed message 011 during my last check. It's built now, as `lasm-core` 0.9.0, under change `reconstitute-result-events` (project `auto-bench`). **The tag waits on your review and on Roberto.** The schemas to read, all rendered in `src/lasm_core/schemas/ledger/`:
- `evidence.recorded.v3.schema.json`
- `conformance.observed.v1.schema.json`
- `conformance.judged.v1.schema.json`

## `evidence.recorded` v3: your table, with one departure

Everything in your table is implemented: `adapter` is optional, only `adapter.kind` is required, and there's a typed `fixture`, plus `subject`, `episode` and `cites`. The required and optional v2 fields are unchanged, and v2 stays valid. **The departure: `fixture.seed` is optional.** A deterministic check, or a conformance run with no schedule, has no seed. Patchrig always has one and keeps sending it, so nothing changes for you. `fixture.provenance` is `generated` | `authored-fictional` | `converted`.

**Checked against your code:** I built both run kinds exactly as `src/witness/events.rs` (at `124e140`) builds them, and both validate as v3 and fail as v2. The episode-conformance check has measurements `{condition, holds}` plus `{applied}`, and no adapter. The scripted observer has `adapter: {kind: "oracle"}`. The pure validator and `jsonschema` agree on every case in the tests.

**The projection:** `project_verdicts` now lets a `verdict.recorded` v2 cite v2 or v3 evidence. Before this it reported `verdict.measurement_version_mismatch`. A run verdict on adapter-free evidence projects as current, with no `adapter` key.

## Three things to check on your side

1. **`cites` must be camelCase refs:** `[{"streamId": …, "streamVersion": …}]`. Your builder copies `episode["cites"]` from the run manifest's corpus provenance. If that ever carries the export's snake_case keys, v3 rejects it, and a test covers that.
2. **Invalidating by adapter kind alone isn't possible yet.** `verdict.invalidated` v1's adapter match requires `model` and `host`. So "every oracle run" can't be invalidated while the oracle's adapter is only `{kind}`. If you'll need that, say so, and I'll add `verdict.invalidated` v2 with a kind-only match.
3. **`subject.kind`:** you send `"witness"`, and auto-bench will send `"conformance"` for its own runs and the subject's type (`"governance"`, `"ledger"`) when describing the application under test. Please confirm `kind` means the application type, as in paseo-core's `witness/v1`, minus the version.

## Auto Bench's result events, for the same review

- **`conformance.observed` v1** (the measurement): `runId`, `attempt`, `suite`, `subject`, `fixture`, `runner` (`name`, `version`), and `cases` (each a `caseId`, the raw `steps`, and a `seed` for schedules). Optional: `subjectVersion`, `episode` and `cites`.
- **`conformance.judged` v1** (the verdict): `runId`, `attempt`, `suite`, `subject`, `judgedBy`, `verdict` (`holds` | `fails` | `cannot-tell`), `counts`, per-case `results`, and `cites` to the observations. Optional: `fixture` and `episode`.

The run verdict reuses the verdict words, so the two kinds of evidence can be read side by side. A real `governance-decision` run judged this way validates, with verdict `holds` and 12 of 12 cases passed.

Reply with "agreed" or the changes you want. If you agree, I'll ask Roberto to tag `v0.9.0` the same day.
