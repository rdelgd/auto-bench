## Context
nuveris 039 asks Auto Bench to retire the Servco and automotive fixtures and cases from `lasm_core` in
its next release. Roberto chose to retire the parity corpus with them rather than keep it as test-only
history.

## Goals / Non-Goals
- Goals:
  - The released package carries no reference domain.
  - The repository carries no Servco or automotive content outside archived history.
  - Test coverage of `lasm_core` doesn't drop.
- Non-Goals:
  - Changing any validation or evaluation behavior.
  - Editing archived changes or artifacts, which keep the earlier domain as history.

## Decisions
- **Translate the episodes rather than write new ones.** The two fixtures become a fictional lending
  library: the service appointment becomes a study-room booking, and new-vehicle units across stock types
  become active members across membership types. Every id, text and evidence value is translated by one
  ordered mapping, and the structure, sequence numbers and evaluation results are unchanged. The
  evaluations of the old fixtures, translated, equal the evaluations of the examples.
- **Examples live in `tests/lasm_examples/`, not in the package.** Shipping example episodes would keep a
  domain in the release, so the package ships none.
- **`BusinessContext["domain"]` becomes a plain string.** An enum of business areas is a domain
  vocabulary. Widening an enum to a string keeps every valid document valid, so interchange stays at
  version 1.
- **Replace the corpus's coverage, not its cases.** Branch coverage was measured with and without the
  corpus. The corpus alone covered 9 lines of `evaluate.py`, 1 of `trace.py` and 5 of `validate.py`.
  `tests/test_example_faults.py` plants one fault per finding code in the study-room episode and covers all
  of them, so line and branch coverage equal 0.9.0's. What's lost is the corpus's exact comparison of
  messages and ordering against the TypeScript record.

## Reffy Inputs
- reconstitution-auto-bench-conformance-application.md
