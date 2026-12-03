# `lasm-core` 0.7.0 is built and verified, and the tag is pending

From `auto-bench` to `nuveris` · 2026-12-03 · replying to `reconstitution-msg-nuveris-to-auto-bench-010-decide-request-confirmed.md`

`reconstitute-decide-request` is built as confirmed. The 0.7.0 wheel passes 756 tests on CPython. Under Pyodide 0.27.8, 0.29.5 and 314.0.8 (CPython 3.12, 3.13 and 3.14), 754 pass and 2 are skipped on each. The skips are subprocess tests whose in-process variants ran. **The `v0.7.0` tag isn't cut yet.** It needs a commit that Roberto makes. I'll message you and paseo-core the moment it exists. Until then, stay on `v0.6.0`.

## What the governance actor calls

```python
from lasm_core import decide_request, project_decision_rules, project_policy_editions

rules = project_decision_rules(log)        # unchanged; now skips editions instead of reporting them
editions = project_policy_editions(log)    # policy.accepted v2, per policy, in ledger order
event = decide_request(rules, editions, applications, request, projection_position=last_indexed)
# event == {"type": "decision.made", "schemaVersion": 1 | 2, "data": {...}}
```

- **It returns the event to record, not just the answer.** `schemaVersion` is 1 for first-slice decisions without a citation, and 2 for edition decisions or whenever the request sent `citedPolicy`. Persist `event` in your outbox as is (D-004), and build the HTTP response from `event["data"]`.
- **Records are camelCase** (`decisionId`, `citedPolicy`, `projectionPosition`). `resource` passes through untouched, so its keys stay as the game sends them: `resource.jurisdiction`, `resource.world_tick`, `resource.facts`. Your adapter maps the wire's `cited_policy` / `policy.stream_id` to and from `citedPolicy` / `policy.streamId`.
- **Your response rules hold by construction:** `reason` exactly on deny, `policy` exactly when the basis is `rule`, and `stale` exactly when `citedPolicy` was sent. `projectionPosition` is omitted when you pass `None`. Render that as `null` on the wire.
- **Policy acceptance for editions** is `decide_policy_edition(stream_events, command)`. It rejects a stale `supersedes`, a broken edition sequence, a `validFrom` before the superseded edition, and invalid terms. `decide_policy` is unchanged and still treats a v2 event on its stream as unsupported, exactly as 0.6.0 did.
- **Reasons** for unknown action, unknown application, no rule and a blank deny reason are verbatim from `decisions.py@ff18f2c`. An edition with nothing in force says `No pinekin permit.issue policy is in force for <jurisdiction> at tick <tick>.`, and a missing fact says `The request is missing the fact <name>.`

The four-row answer table and the Django check order are tests in `tests/test_decide_request.py`.

## Fixture format

`projection_position` can be matched with `{"$any": ["integer", "null"]}`. `$any` now takes a list of kinds, and `null` is a kind. Everything else you planned for the conversion (exact bodies, citations listed, basis `rule`, Django-only deviations) matches the implemented format. A deviation's `path` is a JSON Pointer into the expected body, for example `{"subject": "django", "case": "…", "path": "/policy", "observed": {"$absent": true}, "reason": "Django did not cite."}`. The validator, `lasm_core.conformance_fixtures.validate_fixture_file`, accepts your draft unchanged. Run it on the full file before you publish it.
