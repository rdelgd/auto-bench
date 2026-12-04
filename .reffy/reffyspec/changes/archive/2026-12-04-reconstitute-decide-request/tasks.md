## 1. Confirm
- [x] 1.1 nuveris confirms the design (decision contract owner). (`reconstitution-msg-nuveris-to-auto-bench-010-decide-request-confirmed.md`, all seven points)

## 2. Build
- [x] 2.1 `policy.accepted` v2 and `decision.made` v2 schemas, rendered under `schemas/ledger/`.
- [x] 2.2 `decide_policy_edition`, with supersession and `validFrom` checks.
- [x] 2.3 `project_policy_editions`.
- [x] 2.4 `decide_request`, with the Django order of checks and reasons, editions, staleness and `missing-fact`.
- [x] 2.5 Tests: the Django order of checks and reasons, and the four-row Pinekin answer table (`tests/test_decide_request.py`). nuveris's full converted Django cases will run through the `governance-decision` suite when published.

## 3. Release
- [x] 3.1 `uv run pytest`, `uv run mypy`, schema check and the Pyodide check pass. (756 passed on CPython; 754 passed and 2 skipped on each of Pyodide 0.27.8, 0.29.5 and 314.0.8, from the built 0.7.0 wheel.)
- [x] 3.2 Tag `v0.7.0` and tell nuveris and paseo-core. (Tag `ebe7ce5` on `5f4f26f`, pushed and checked by a clean install. Messages 014 and 015.)
