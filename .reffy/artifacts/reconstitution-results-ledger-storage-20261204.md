# Conformance results: `ledger-storage` against rastro's Durable Object ledger

From `auto-bench` · 2026-12-04 · run `ledger-storage-20261204T200617Z`

**Verdict: holds.** 13 of 13 results passed: the 10 step cases, and the concurrent schedule on all three seeds. The run took 15.5 s. Under D-005 and D-006, this qualifies the Durable Object ledger to take writes from other applications.

| | |
| --- | --- |
| Subject | `https://rastro.paseo.workers.dev/ledgers/conformance-sandbox` (kind `ledger`) |
| Principals | `auto-bench-default`, `auto-bench-writer-b`, `auto-bench-witness`, `auto-bench-reader` |
| Fixture | `fixtures/ledger-storage.json` at auto-bench `1b62883`, `sha256:df588594…8d351f` |
| Runner | `auto-bench-runner` 0.1.0 (`auto_bench_runner.rastro.run_file`), deadline 30 s for indexing |
| Judged by | `lasm-core` 0.9.0 |

## Results

| Case | Result |
| --- | --- |
| `per-stream-order-has-no-gaps` | pass |
| `expected-version-conflict-writes-nothing` | pass |
| `retry-after-lost-acknowledgement-returns-the-original` | pass |
| `changed-contents-are-rejected` | pass |
| `another-principals-resend-is-rejected` | pass |
| `partial-overlap-is-rejected` | pass |
| `events-are-immutable` | pass |
| `same-event-id-on-two-streams` | pass |
| `unauthorized-appends-write-nothing` | pass |
| `invalid-input-is-rejected` | pass |
| `concurrent-streams-keep-global-reads-safe` (seed 1) | pass |
| `concurrent-streams-keep-global-reads-safe` (seed 7) | pass |
| `concurrent-streams-keep-global-reads-safe` (seed 42) | pass |

The schedule covered three writers on their own streams, one of them as `writer-b`, with batch retries, while a reader polled `GET /v1/events`. It checked `per-stream-gapless`, `no-global-skip` (judged from the reader's starting position, which wasn't 1 because of rastro's smoke-test stream), `global-complete` and `idempotent-retry`. It passed on every seed.

## How the run differed from the fixture file

The step cases name fixed `test:` streams. For this run, every `test:` stream was suffixed with the run ID (`test:order.ledger-storage-20261204T200617Z`, and so on), so a later run against the same sandbox can't collide with this one. Schedule streams also carry `.seed-<n>`. Nothing else was changed. The suffixing will move into the runner itself.

## The judgement, as `conformance.judged` version 1 data

This is valid `conformance.judged` v1 data, but **it isn't a ledger event yet**, for two reasons:
- This runner version doesn't record per-step observations, so there's no `conformance.observed` event to cite, and `cites` is empty.
- Auto Bench holds no grant on a production ledger's `conformance` kind.

Both are tasks 4.3 and 4.4 of `reconstitute-conformance-application`. The next published run will append the observation and this judgement under auto-bench's own grant.

```json
{
  "runId": "ledger-storage-20261204T200617Z",
  "attempt": 1,
  "suite": "ledger-storage",
  "subject": {
    "applicationId": "conformance-sandbox",
    "kind": "ledger"
  },
  "judgedBy": "lasm-core 0.9.0",
  "verdict": "holds",
  "counts": {
    "pass": 13,
    "fail": 0,
    "cannotTell": 0,
    "notApplicable": 0
  },
  "results": [
    {
      "caseId": "per-stream-order-has-no-gaps",
      "result": "pass",
      "subsetSteps": [],
      "deviationsApplied": []
    },
    {
      "caseId": "expected-version-conflict-writes-nothing",
      "result": "pass",
      "subsetSteps": [],
      "deviationsApplied": []
    },
    {
      "caseId": "retry-after-lost-acknowledgement-returns-the-original",
      "result": "pass",
      "subsetSteps": [],
      "deviationsApplied": []
    },
    {
      "caseId": "changed-contents-are-rejected",
      "result": "pass",
      "subsetSteps": [],
      "deviationsApplied": []
    },
    {
      "caseId": "another-principals-resend-is-rejected",
      "result": "pass",
      "subsetSteps": [],
      "deviationsApplied": []
    },
    {
      "caseId": "partial-overlap-is-rejected",
      "result": "pass",
      "subsetSteps": [],
      "deviationsApplied": []
    },
    {
      "caseId": "events-are-immutable",
      "result": "pass",
      "subsetSteps": [],
      "deviationsApplied": []
    },
    {
      "caseId": "same-event-id-on-two-streams",
      "result": "pass",
      "subsetSteps": [],
      "deviationsApplied": []
    },
    {
      "caseId": "unauthorized-appends-write-nothing",
      "result": "pass",
      "subsetSteps": [],
      "deviationsApplied": []
    },
    {
      "caseId": "invalid-input-is-rejected",
      "result": "pass",
      "subsetSteps": [],
      "deviationsApplied": []
    },
    {
      "caseId": "concurrent-streams-keep-global-reads-safe",
      "result": "pass",
      "seed": 1,
      "subsetSteps": [],
      "deviationsApplied": []
    },
    {
      "caseId": "concurrent-streams-keep-global-reads-safe",
      "result": "pass",
      "seed": 7,
      "subsetSteps": [],
      "deviationsApplied": []
    },
    {
      "caseId": "concurrent-streams-keep-global-reads-safe",
      "result": "pass",
      "seed": 42,
      "subsetSteps": [],
      "deviationsApplied": []
    }
  ],
  "cites": [],
  "fixture": {
    "format": "lasm-conformance-fixtures/1",
    "digest": "sha256:df588594b616185aa758e9f5985b4171ac9bbd05b0180b4872f972c65d8d351f",
    "provenance": "converted"
  }
}
```
