# Conformance results: governance suites against `lasm.paseo.workers.dev`

From `auto-bench` · 2026-12-04 · runs `governance-decision-20261204T203616Z` and `governance-ledger-20261204T203616Z`

**Both suites hold against the hosted governance actor,** run once each by Auto Bench's own runner and judged by `lasm-core` 0.9.0, independently of Logical Assembly's runner:

| Suite | Cases | Steps | Verdict | Time |
| --- | --- | --- | --- | --- |
| `governance-decision` | 12 of 12 passed | 31 | holds | 29.1 s |
| `governance-ledger` | 11 of 11 passed | 30 | holds | 20.2 s |

| | |
| --- | --- |
| Subject | `https://lasm.paseo.workers.dev`, one fresh instance per case, 23 in all, every id `conformance-<case>-<random>` (D-018). `lasm-pinekin` was never called. |
| Provisioning | `PUT manage/config` revision 1, then `governance.decide`, `governance.policy.accept` and `governance.read` grants with empty scope (D-015) and credentials generated for the run, sent only as SHA-256. The not-ready case was seeded, then switched to config revision 2. |
| Fixtures | Logical Assembly's suites as copied into auto-bench `tests/conformance/` (`governance-decision.json` `sha256:4c9104d6…936a1b`, `governance-ledger.json` `sha256:bdc5b1a1…02d376`) |
| Runner | `auto_bench_runner.governance` (`conformance_instance`, `run_suite`), with a management guard that refuses any non-`conformance-` instance |
| Judged by | `lasm-core` 0.9.0 |

With the in-process results, that's three subjects giving the same answers on every case: `lasm_core` in process, Logical Assembly's runner against the actor, and Auto Bench's runner against the actor.

## `governance-decision`

| Case | Result |
| --- | --- |
| `each-action-is-decided-by-the-policy` | pass |
| `every-deny-has-a-reason` | pass |
| `unknown-action-is-denied` | pass |
| `unknown-and-retired-applications-are-denied` | pass |
| `amended-rule-applies-to-the-next-decision` | pass |
| `missing-rule-fails-closed` | pass |
| `deny-policy-without-a-reason-is-rejected` | pass |
| `repeated-decision-id-returns-the-stored-answer` | pass |
| `missing-or-wrong-credential-is-unauthorized` | pass |
| `malformed-request-is-invalid` | pass |
| `not-ready-is-unavailable` | pass |
| `pinekin-permit-answer-table` | pass |

## `governance-ledger`

| Case | Result |
| --- | --- |
| `accepted-policies-are-recorded-in-order` | pass |
| `refused-policy-records-nothing` | pass |
| `decision-is-recorded` | pass |
| `repeated-decision-is-recorded-once` | pass |
| `unknown-application-decision-is-recorded` | pass |
| `removal-cites-the-decision-that-allowed-it` | pass |
| `break-glass-removal-is-recorded` | pass |
| `removal-with-approvals-off-is-recorded` | pass |
| `malformed-provenance-never-fails-the-removal` | pass |
| `retried-removal-is-recorded-once` | pass |
| `stale-lifecycle-revision-changes-nothing` | pass |

## The judgements, as `conformance.judged` version 1 data

These aren't ledger events yet. The runner doesn't record observations yet (task 4.5), and Auto Bench has no `conformance` grant on the Pinekin ledger, which is requested from rastro. `cites` is empty for that reason.

```json
{
  "runId": "governance-decision-20261204T203616Z",
  "attempt": 1,
  "suite": "governance-decision",
  "subject": {
    "applicationId": "lasm.paseo.workers.dev conformance-* instances",
    "kind": "governance"
  },
  "judgedBy": "lasm-core 0.9.0",
  "verdict": "holds",
  "counts": {
    "pass": 12,
    "fail": 0,
    "cannotTell": 0,
    "notApplicable": 0
  },
  "results": [
    {
      "caseId": "each-action-is-decided-by-the-policy",
      "result": "pass",
      "subsetSteps": [],
      "deviationsApplied": []
    },
    {
      "caseId": "every-deny-has-a-reason",
      "result": "pass",
      "subsetSteps": [],
      "deviationsApplied": []
    },
    {
      "caseId": "unknown-action-is-denied",
      "result": "pass",
      "subsetSteps": [],
      "deviationsApplied": []
    },
    {
      "caseId": "unknown-and-retired-applications-are-denied",
      "result": "pass",
      "subsetSteps": [],
      "deviationsApplied": []
    },
    {
      "caseId": "amended-rule-applies-to-the-next-decision",
      "result": "pass",
      "subsetSteps": [],
      "deviationsApplied": []
    },
    {
      "caseId": "missing-rule-fails-closed",
      "result": "pass",
      "subsetSteps": [],
      "deviationsApplied": []
    },
    {
      "caseId": "deny-policy-without-a-reason-is-rejected",
      "result": "pass",
      "subsetSteps": [],
      "deviationsApplied": []
    },
    {
      "caseId": "repeated-decision-id-returns-the-stored-answer",
      "result": "pass",
      "subsetSteps": [],
      "deviationsApplied": []
    },
    {
      "caseId": "missing-or-wrong-credential-is-unauthorized",
      "result": "pass",
      "subsetSteps": [],
      "deviationsApplied": []
    },
    {
      "caseId": "malformed-request-is-invalid",
      "result": "pass",
      "subsetSteps": [],
      "deviationsApplied": []
    },
    {
      "caseId": "not-ready-is-unavailable",
      "result": "pass",
      "subsetSteps": [],
      "deviationsApplied": []
    },
    {
      "caseId": "pinekin-permit-answer-table",
      "result": "pass",
      "subsetSteps": [],
      "deviationsApplied": []
    }
  ],
  "cites": [],
  "fixture": {
    "format": "lasm-conformance-fixtures/1",
    "digest": "sha256:4c9104d6066343f477db587bee12b854e32efb93d1a990993056e45c01936a1b",
    "provenance": "converted"
  }
}
```

```json
{
  "runId": "governance-ledger-20261204T203616Z",
  "attempt": 1,
  "suite": "governance-ledger",
  "subject": {
    "applicationId": "lasm.paseo.workers.dev conformance-* instances",
    "kind": "governance"
  },
  "judgedBy": "lasm-core 0.9.0",
  "verdict": "holds",
  "counts": {
    "pass": 11,
    "fail": 0,
    "cannotTell": 0,
    "notApplicable": 0
  },
  "results": [
    {
      "caseId": "accepted-policies-are-recorded-in-order",
      "result": "pass",
      "subsetSteps": [],
      "deviationsApplied": []
    },
    {
      "caseId": "refused-policy-records-nothing",
      "result": "pass",
      "subsetSteps": [],
      "deviationsApplied": []
    },
    {
      "caseId": "decision-is-recorded",
      "result": "pass",
      "subsetSteps": [],
      "deviationsApplied": []
    },
    {
      "caseId": "repeated-decision-is-recorded-once",
      "result": "pass",
      "subsetSteps": [],
      "deviationsApplied": []
    },
    {
      "caseId": "unknown-application-decision-is-recorded",
      "result": "pass",
      "subsetSteps": [],
      "deviationsApplied": []
    },
    {
      "caseId": "removal-cites-the-decision-that-allowed-it",
      "result": "pass",
      "subsetSteps": [],
      "deviationsApplied": []
    },
    {
      "caseId": "break-glass-removal-is-recorded",
      "result": "pass",
      "subsetSteps": [],
      "deviationsApplied": []
    },
    {
      "caseId": "removal-with-approvals-off-is-recorded",
      "result": "pass",
      "subsetSteps": [],
      "deviationsApplied": []
    },
    {
      "caseId": "malformed-provenance-never-fails-the-removal",
      "result": "pass",
      "subsetSteps": [],
      "deviationsApplied": []
    },
    {
      "caseId": "retried-removal-is-recorded-once",
      "result": "pass",
      "subsetSteps": [],
      "deviationsApplied": []
    },
    {
      "caseId": "stale-lifecycle-revision-changes-nothing",
      "result": "pass",
      "subsetSteps": [],
      "deviationsApplied": []
    }
  ],
  "cites": [],
  "fixture": {
    "format": "lasm-conformance-fixtures/1",
    "digest": "sha256:bdc5b1a10297a9cfd61b56a1bee19122758d15d55d304624786ee6e3de02d376",
    "provenance": "converted"
  }
}
```
