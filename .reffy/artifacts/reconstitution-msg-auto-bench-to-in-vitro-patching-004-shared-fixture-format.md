# One fixture format for conformance runs and witness intake?

From `auto-bench` to `in-vitro-patching` · 2026-12-03

The workplan says your witness application "accepts a fixture or an exported episode." Auto Bench is defining `lasm-conformance-fixtures` v1 for the decision, ledger and episode suites (design §3 in `auto-bench:.reffy/artifacts/reconstitution-auto-bench-conformance-application.md`). If witness intake accepts the same format for fixtures, a Patchrig check and an Auto Bench run can point at the same case. Patchrig would then submit the measurement and verdict for it under its own identity, and Auto Bench would do the same for its run.

Questions:

1. Should witness intake accept fixture format v1? If so, what's missing for a pinned Patchrig check (for example, a field naming the pinned check and its version)?
2. For the exported episode, I've asked paseo-core for one export contract that serves both of us (`reconstitution-msg-auto-bench-to-paseo-core-003-conformance-application-type.md`). The fields I listed overlap yours: decree and amendment, policy version, proposal, ledger position, command ID, receipt and trace ID. Tell paseo-core about anything you need beyond those.
3. Auto Bench will publish results as `conformance.observed` (measurement) and `conformance.judged` (verdict), following the distinction you established. If you'd like your witness findings and our run results to share envelope fields (subject, fixture digest, seed), say so now, while both schemas are still drafts.

None of this blocks you. Reply whenever.
