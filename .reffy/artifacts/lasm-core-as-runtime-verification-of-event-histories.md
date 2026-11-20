# lasm-core as Runtime Verification of Event Histories

Status: exploratory
Date: 2026-11-20
Authors: Roberto Delgado, Claude

This is a local note. It hasn't been pushed to the remote yet.

## Prompt

Richard MacManus, "The War Against Slop and an Emerging Weapon to Fight it:
Formal Verification" (Latent Space, 2026-11-20,
<https://latent.space/p/formal-verification/>), covers the companies making
formal verification practical with AI: &Truth (Clark Barrett, co-creator of
cvc5), Harmonic's Aristotle, Axiom's AxiomProver and AXLE, and Theorem's work
with Anthropic. Its thread: AI writes the proofs, and Lean checks every step.
Specs become the developer's main work ("veri-coding"). Testing finds bugs,
but only verification tells you when you're done.

The question: **can lasm_core be thought of as formal verification, but for
events?**

## Summary

1. **The setup matches.** An untrusted, AI-driven producer proposes. A small,
   trusted checker accepts or rejects. Patchrig and the LLMs are the prover,
   and lasm_core is the kernel.
2. **The accurate name is runtime verification.** Formal verification proves
   a property for *all* inputs. Lasm_core checks *each* event and each history
   as it arrives. Checking event traces against formal properties is an
   established field, runtime verification, and it's the right prior art to
   cite.
3. **Events add a gap that code doesn't have.** Code verification is limited
   by the spec. Event verification is also limited by the world. An event
   *claims* something happened. Lasm_core can establish that a history of
   claims is well formed and consistent, but never that the claims are true.
4. **There's a cheap way in.** Write the invariants down as trace properties,
   test them over generated histories, then prove one projection in Lean.

## Where the Analogy Holds

**The kernel is small and trusted, and the prover isn't trusted.** Lean's
value is that nobody has to trust the AI that wrote the proof, only the
checker. The same separation runs through the stack:

| Formal verification | Logical Assembly |
| --- | --- |
| AI prover (Aristotle, AxiomProver) | patchrig, scorers, LLM adapters |
| Proof term | `evidence.recorded` / `verdict.recorded` events |
| Lean kernel | lasm_core validators and projections |
| "Unverified until checked" | "Candidate is not truth" (`naming-the-agentic-control-layer.md`, `lasm-binding-record-as-the-sovereign-unit.md`) |
| Spec written first | `preregistration` and `predicted`, fixed before the run |

**Spec first is already the practice.** Barrett expects developer time to
shift toward writing and reviewing specs. Patchrig already works this way:
claims and predictions are preregistered, and the verdict is scored against
them.

**The core is shaped for verification.** Ledger semantics are sans-IO pure
functions. `ledger.py` says "Nothing here consults a clock: event times are
carried as data," and `tests/test_sans_io.py` enforces that I/O is
unavailable. Pure folds over sequences are the easiest kind of code to state
properties about and prove.

**Recent work has been ruling out invalid states.** Commit `45414d3` enforces
exact lengths on version 2 commits and dates, because a prefix or a
differently formatted date would make exact-match invalidations *silently
miss*. That's verification instinct: make the wrong state unrepresentable
rather than hope no one produces it.

## Where It Stops

**Per-trace checking, not universal proof.** What lasm_core does today is
check each event's shape (`shape_findings`), check commands (for example,
`policy.reason_required`: a deny needs a reason), and report findings while
projecting (for example, `retraction.unknown_invalidation`). Each check runs
on the history it's given. Nothing yet proves that a property holds for
*every* history. That makes it runtime verification, and it's worth saying
so precisely.

**Events add a gap past the spec.** For code, verification's last gap is the
spec: you can prove the program meets the spec, not that the spec is what you
meant. Events add a second gap, because they assert facts about the world:

| Layer | What can be established | By whom |
| --- | --- | --- |
| Shape | Each event matches its versioned schema | lasm_core (today) |
| Consistency | The history's cross-references and folds agree | lasm_core projections (today) |
| Integrity | The history is complete, ordered, and unaltered | Rastro |
| Correspondence | The claims are true of the world | Nobody can prove this. It is recorded as disagreement. |

The last row is where `lasm-core-note-on-pattern-as-ledger-unit.md` lives.
Overlay error, the first prediction-versus-verdict divergence in patchrig's
Gemini finding, and the missing case-level human ruling are all about
correspondence. That suggests a division of labor: **verify everything up to
correspondence, then make correspondence visible rather than provable.**

**"Verification tells you when you're done."** For a history, a projection
with no findings is the closest equivalent: the record is consistent, so
there's nothing left to reconcile. It isn't "done" in the sense that the
world agrees.

## A Precise Statement

> lasm_core verifies that a history of claims is well-formed and consistent
> (runtime verification of event traces). Rastro guarantees that history is
> complete and unaltered. Truth about the world stays an open, ledgered
> disagreement between the witness and the mask. It is measured, never
> proven.

## A Path, Cheapest First

1. **Write the invariants as trace properties.** Today they're implicit in
   validators, docstrings, and tests. Candidates (to check, not yet
   asserted):
   - Every `decision.made` with `decision: deny` carries a non-empty reason.
   - Projections are deterministic: the same history gives the same
     projection.
   - Events of other types don't change a projection. For example,
     `project_decision_rules` ignores everything except `policy.accepted`.
   - Retracting an invalidation gives the same verdict projection as if the
     invalidation had never been appended.
   - Every verdict's `cites` resolves to evidence in the history, or the
     projection reports a finding.
2. **Test them over generated histories.** Property-based testing over random
   event histories, for example with Hypothesis. Note that the package
   currently has zero runtime dependencies. Hypothesis would only be a test
   dependency, so that still holds.
3. **Prove one projection in Lean.** `project_decision_rules` is a short,
   pure fold, last-writer-wins per `(binding, action)`, and is the obvious
   first target. This is the article's "LLM-scaled verification" applied to
   our own kernel. The open question is how to keep a Lean model and the
   Python implementation in step. The existing `test_parity.py` pattern may
   be part of the answer.

## Open Questions

- Should the trace properties live in the ReffySpec specs as requirements, so
  that each one is a named, reviewable spec item?
- Do the properties need temporal logic (for example, "an invalidation is
  eventually either retracted or permanent") or are they all expressible as
  folds?
- Is "runtime verification" the outward-facing name, or does it undersell
  the idea next to "formal verification" for audiences that know neither?
- Where does a case-level human ruling (from the pattern note) sit in this
  picture: as another claim to check for shape and consistency, or as the
  one input the system treats as an axiom?
