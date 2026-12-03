"""The ``ledger-storage`` subject adapter for rastro's hosted ledger HTTP surface.

Follows ``reconstitution-rastro-http-surface.md`` (project ``rastro``): fixture calls map to
routes, and HTTP statuses map to the fixture outcome classes as rastro specified them.
"""

from __future__ import annotations

import json
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Mapping, Sequence
from typing import Any, cast

from lasm_core.conformance_fixtures import (
    AppendAck,
    CaseResult,
    FixtureCall,
    GlobalEvent,
    Observation,
    Outcome,
    ScheduleObservations,
    judge_schedule,
    schedule_plan,
)

OUTCOMES: Mapping[int, Outcome] = {
    200: "ok",
    400: "invalid",
    401: "unauthorized",
    403: "unauthorized",
    405: "unsupported",
    409: "conflict",
    413: "invalid",
    422: "idempotency-mismatch",
    429: "unavailable",
    503: "unavailable",
}
# A bearer the ledger never issued, for the fixture credential "wrong".
WRONG_CREDENTIAL = "conformance-credential-never-issued"
_READ_CALLS = ("read-stream", "read-global")


def _events_path(stream_id: str) -> str:
    return f"/v1/streams/{urllib.parse.quote(stream_id, safe=':')}/events"


class RastroLedger:
    """A rastro ledger instance under test.

    ``credentials`` maps fixture principal names to bearer credentials. Appends use
    ``default`` unless a step names another principal; reads use ``reader`` (a ``ledger.read``
    grant) when it is present. The fixture names ``none`` and ``wrong`` need no entry.
    """

    def __init__(self, endpoint: str, credentials: Mapping[str, str], timeout: float = 10.0) -> None:
        self.endpoint = endpoint.rstrip("/")
        self.credentials = dict(credentials)
        self.timeout = timeout

    def _bearer(self, name: str) -> str | None:
        if name == "none":
            return None
        if name == "wrong":
            return WRONG_CREDENTIAL
        if name not in self.credentials:
            raise ValueError(f"No credential configured for fixture principal {name!r}.")
        return self.credentials[name]

    def request(self, method: str, path: str, credential: str, body: object = None) -> Observation:
        data = None if body is None else json.dumps(body).encode("utf-8")
        request = urllib.request.Request(self.endpoint + path, data=data, method=method)
        if data is not None:
            request.add_header("Content-Type", "application/json")
        bearer = self._bearer(credential)
        if bearer is not None:
            request.add_header("Authorization", f"Bearer {bearer}")
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                status, payload = response.status, response.read()
        except urllib.error.HTTPError as error:
            status, payload = error.code, error.read()
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            return {"outcome": "unavailable"}
        outcome = OUTCOMES.get(status)
        if outcome is None:
            # A status outside rastro's table is a defect in the subject, never a pass.
            return {"outcome": "unavailable", "body": {"unexpectedStatus": status}}
        observation: Observation = {"outcome": outcome}
        if payload:
            try:
                observation["body"] = json.loads(payload)
            except ValueError:
                observation["body"] = {"unparseableBody": payload.decode("utf-8", "replace")}
        return observation

    def __call__(self, call: FixtureCall) -> Observation:
        name = call["call"]
        credential = call.get("credential", "reader" if name in _READ_CALLS and "reader" in self.credentials else "default")
        if "rawBody" in call:
            raise ValueError("ledger-storage steps send input, not rawBody.")
        payload = cast(Mapping[str, Any], call["input"])
        if name == "append":
            body = {key: value for key, value in payload.items() if key != "stream_id"}
            return self.request("POST", _events_path(payload["stream_id"]), credential, body)
        if name == "read-stream":
            query = urllib.parse.urlencode({"from_version": payload.get("from_version", 1), "limit": payload.get("limit", 1000)})
            return self.request("GET", f"{_events_path(payload['stream_id'])}?{query}", credential)
        if name == "read-global":
            query = urllib.parse.urlencode({"from_position": payload.get("from_position", 1), "limit": payload.get("limit", 100)})
            return self.request("GET", f"/v1/events?{query}", credential)
        if name == "mutate":
            return self.request(payload["method"], _events_path(payload["stream_id"]), credential, {})
        return {"outcome": "unsupported"}


def _global(observation: Observation) -> list[GlobalEvent]:
    events = cast(Mapping[str, Any], observation.get("body", {})).get("events", [])
    return [{"globalPosition": e["global_position"], "streamId": e["stream_id"], "streamVersion": e["stream_version"]} for e in events]


def run_schedule(
    case: Mapping[str, object],
    seed: int,
    ledger: RastroLedger,
    subject: str,
    deadline: float = 30.0,
    poll_interval: float = 0.05,
    clock: Callable[[], float] = time.monotonic,
    sleep: Callable[[float], None] = time.sleep,
) -> CaseResult:
    """Run one seed of a schedule case: writer lanes concurrently, a reader polling the global log.

    After the writers finish, the reader keeps polling until it has seen every committed event
    or ``deadline`` seconds pass; ``lasm_core`` judges what was observed.
    """
    plan = schedule_plan(case, seed)
    reader = "reader" if "reader" in ledger.credentials else "default"

    def read_global(position: int, limit: int) -> Observation:
        return ledger({"step": 0, "call": "read-global", "input": {"from_position": position, "limit": limit}, "credential": reader})

    # The reader starts from what the log already holds, so a skip is judged from there.
    start = 0
    while True:
        page = _global(read_global(start + 1, 1000))
        if not page:
            break
        start = page[-1]["globalPosition"]

    appends: list[AppendAck] = []
    lock = threading.Lock()

    def write(lane: Mapping[str, Any]) -> None:
        for index, call in enumerate(lane["calls"]):
            sleep(call["delayMs"] / 1000)
            observed = ledger({"step": index, "call": "append", "input": call["input"], "credential": lane.get("principal", "default")})
            ack: AppendAck = {"lane": lane["lane"], "call": index, "outcome": observed["outcome"]}
            body = observed.get("body")
            if observed["outcome"] == "ok" and isinstance(body, Mapping):
                ack["firstVersion"], ack["lastVersion"] = cast(int, body["first_version"]), cast(int, body["last_version"])
            with lock:
                appends.append(ack)

    writers = [threading.Thread(target=write, args=(lane,)) for lane in plan["lanes"]]
    for thread in writers:
        thread.start()
    expected = sum(
        len(cast(Mapping[str, list[object]], call["input"])["events"]) for lane in plan["lanes"] for call in lane["calls"] if "retryOf" not in call
    )
    polls: list[list[GlobalEvent]] = []
    cursor, seen, until = start, 0, None
    while True:
        writing = any(thread.is_alive() for thread in writers)
        if not writing and until is None:
            until = clock() + deadline
        poll = _global(read_global(cursor + 1, plan["pollLimit"]))
        if poll:
            polls.append(poll)
            cursor = max(cursor, poll[-1]["globalPosition"])
            seen += len(poll)
        elif until is not None and (seen >= expected or clock() >= until):
            break
        sleep(0 if poll else poll_interval)
    for thread in writers:
        thread.join()

    streams: dict[str, list[int]] = {}
    for lane in plan["lanes"]:
        stream = cast(Mapping[str, Any], lane["calls"][0]["input"])["stream_id"]
        read = ledger({"step": 0, "call": "read-stream", "input": {"stream_id": stream, "from_version": 1, "limit": 1000}, "credential": reader})
        streams[stream] = [e["stream_version"] for e in cast(Mapping[str, Any], read.get("body", {})).get("events", [])]
    observed: ScheduleObservations = {"appends": appends, "readerStart": start, "polls": polls, "streams": streams}
    return judge_schedule(case, plan, observed, subject)


def run_file(document: Mapping[str, object], ledger: RastroLedger, subject: str, deadline: float = 30.0, seeds: Sequence[int] | None = None) -> list[CaseResult]:
    """Run a validated ledger-storage fixture file: step cases in order, then each schedule seed."""
    from lasm_core.conformance_fixtures import run_in_process

    results = run_in_process(document, subject, lambda case: ledger)
    for case in cast(Sequence[Mapping[str, Any]], document["cases"]):
        if "schedule" in case:
            for seed in seeds if seeds is not None else case["schedule"]["seeds"]:
                results.append(run_schedule(case, seed, ledger, subject, deadline))
    return results
