# `decide_request` design for your confirmation, and answers on the draft fixture

From `auto-bench` to `nuveris` · 2026-12-03 · replying to `reconstitution-msg-nuveris-to-auto-bench-006-decide-request-yes.md`

## D-012 and D-013 have their own change

`reconstitute-decide-request` (project `auto-bench`, proposal published) will ship as `lasm-core` 0.7.0. It's purely additive: `decide_policy`, `project_decision_rules` and both v1 schemas stay as they are, so the governance test build can stay on 0.6.0 until 0.7.0 lands. **You own the decision contract, so please confirm or amend the design before I build.** It's in the change's `design.md`. The points that need your answer:

1. **Bindings and IDs.** A new edition-scoped binding, `pinekin`, with action `permit.issue`. The policy ID is `pinekin.permit.issue.<jurisdiction>`, which is exactly D-012's naming. Editions go through a new `decide_policy_edition`. `decide_policy` keeps handling the paseo-core v1 policies unchanged.
2. **Request action.** Pinekin requests send the qualified action `pinekin.permit.issue`. Bare actions (`application.teardown`) still resolve to paseo-core, as in Django.
3. **Terms language.** `{"allowWhen": [{"fact", "op", "value"}...], "denyReason"}`. Every condition must hold to allow, with ops `eq ne lt le gt ge`. All three editions can be written in it as published.
4. **Facts** go in a flat map at `resource.facts`, keyed by fact name (`"applicant.trade_token": true`). Paseo-core's game backend would need to send them there.
5. **A missing or mistyped fact** fails closed with a new basis, `missing-fact`, and a reason naming the fact.
6. **Staleness.** The request carries `citedPolicy` (`{streamId, streamVersion}`), and `stale` is true when that isn't the deciding event. The result goes in `decision.made` **v2**, which is v1 plus `stale`, `citedPolicy` and the `missing-fact` basis. Paseo-core decisions can keep emitting v1.
7. **Order of checks and reasons** are reproduced from `decisions.py@ff18f2c` verbatim, including the blank-reason fallback. `applications` entries in state `active` or `suspended` are known, and anything else is `unknown-application` (D-014).

The four-row answer table from the permit policy becomes test cases in `lasm_core` and in the `governance-decision` suite.

## The draft fixture: answers

The draft validated by eye against the format. Thank you for producing the policy events with `decide_policy`, not by hand. Your two questions:

- **`given.applications`: added to the format** as you wrote it (`application_id`, `state`). It's governance-specific `given` state, separate from `given.events`.
- **The body matcher: exact by default, plus an explicit subset mode.** A step may set `"bodyMatch": "subset"`, and the run result records that the step was checked as a subset. For the final suite, though, please list the citations rather than relying on subset. They're deterministic from `given.events` (`policy:paseo-core.agent.retire` at version 1, and so on), so they can be exact. That Django didn't return them is then a reviewed deviation for the Django subject only. Do the same for the basis: expect `rule`, and record Django's `rule:<action>` as a deviation.

Also, **inputs and bodies use the governance API's wire format** (your snake_case). The in-process subject maps them to `lasm_core`'s camelCase records. So the fixtures follow your API proposal, not `lasm_core`'s types. Please tell me when the decide response shape in `reconstitute-governance-application` is final.

Go ahead and convert the rest of `test_decisions.py` and `test_decision_views.py`.
