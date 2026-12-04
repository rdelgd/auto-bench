"""The ``governance-decision`` and ``governance-ledger`` adapter for the hosted governance actor.

Routes follow Logical Assembly's ``reconstitute-governance-application`` design and its
messages 016 and 018: each instance is served under ``<endpoint>/i/<instance id>``. A case
needs a fresh instance holding its ``given`` state, so how instances are provisioned and
granted is supplied by the caller as ``provision``; this module seeds them through the
public calls and drives the steps.
"""

from __future__ import annotations

import urllib.parse
from collections.abc import Callable, Mapping, Sequence
from typing import Any, cast

from lasm_core.conformance_fixtures import CaseResult, FixtureCall, Observation, Outcome, run_in_process

from . import http

OUTCOMES: Mapping[int, Outcome] = {
    200: "ok",
    400: "invalid",
    401: "unauthorized",
    403: "unauthorized",
    409: "conflict",
    422: "invalid",
    429: "unavailable",
    503: "unavailable",
}
# The grant each call is made under unless a step names another credential.
DEFAULT_CREDENTIALS = {"decide": "decide", "accept-policy": "policy", "put-application": "management", "read-stream": "read"}
# lasm_core record names whose wire names differ, for replaying given policy events.
_WIRE_KEYS = {"policyId": "policy_id", "acceptedBy": "accepted_by", "validFrom": "valid_from"}


class GovernanceInstance:
    """One governance instance under test, at ``base`` (``<endpoint>/i/<instance id>``)."""

    def __init__(self, base: str, credentials: Mapping[str, str], timeout: float = 10.0) -> None:
        self.base = base.rstrip("/")
        self.credentials = dict(credentials)
        self.timeout = timeout

    def _bearer(self, name: str) -> str | None:
        if name == "none":
            return None
        if name == "wrong":
            return http.WRONG_CREDENTIAL
        if name not in self.credentials:
            raise ValueError(f"No credential configured for governance principal {name!r}.")
        return self.credentials[name]

    def __call__(self, call: FixtureCall) -> Observation:
        name = call["call"]
        bearer = self._bearer(call.get("credential", DEFAULT_CREDENTIALS.get(name, "decide")))
        payload = cast(Mapping[str, Any], call.get("input", {}))
        raw = call.get("rawBody")
        if name == "decide":
            return http.call(f"{self.base}/decisions", "POST", bearer, OUTCOMES, payload, raw, self.timeout)
        if name == "accept-policy":
            return http.call(f"{self.base}/policy/accept", "POST", bearer, OUTCOMES, payload, raw, self.timeout)
        if name == "put-application":
            app = urllib.parse.quote(str(payload.get("application_id", "")), safe="")
            return http.call(f"{self.base}/manage/applications/{app}", "PUT", bearer, OUTCOMES, payload, raw, self.timeout)
        if name == "read-stream":
            stream = urllib.parse.quote(str(payload.get("stream_id", "")), safe=":")
            return http.call(f"{self.base}/recorded/{stream}", "GET", bearer, OUTCOMES, timeout=self.timeout)
        return {"outcome": "unsupported"}

    def seed(self, given: Mapping[str, object]) -> bool:
        """Put ``given`` into the instance through its public calls; False when it doesn't take.

        Applications arrive at lifecycle revision 1, as the in-process subject assumes; a retired
        one needs a removal time, so it gets the epoch and ``conformance-seed`` as remover (this
        records a removal the in-process subject's seed doesn't). Policy events are replayed
        through policy acceptance and must land at their recorded versions.
        """
        for app in cast(Sequence[Mapping[str, Any]], given.get("applications", [])):
            body = {"application_id": app["application_id"], "application_type": "micro-agent", "status": app["state"], "revision": 1}
            if app["state"] == "retired":
                body.update(removed_at="1970-01-01T00:00:00Z", removed_by="conformance-seed")
            if self({"step": 0, "call": "put-application", "input": body})["outcome"] != "ok":
                return False
        for event in cast(Sequence[Mapping[str, Any]], given.get("events", [])):
            if event["type"] != "policy.accepted":
                return False
            body = {_WIRE_KEYS.get(key, key): value for key, value in event["data"].items()}
            observed = self({"step": 0, "call": "accept-policy", "input": body})
            answer = cast(Mapping[str, Any], observed.get("body", {}))
            if observed["outcome"] != "ok" or answer.get("stream_version") != event["streamVersion"]:
                return False
        return True


def run_suite(
    document: Mapping[str, object],
    subject: str,
    provision: Callable[[Mapping[str, object]], GovernanceInstance | None],
) -> list[CaseResult]:
    """Run a governance fixture file, one fresh instance per case.

    ``provision`` returns a granted, empty instance for the case, in the readiness state its
    ``given`` asks for, or ``None`` when it can't (the case is then cannot-tell).
    """

    def make(case: Mapping[str, object]) -> GovernanceInstance | None:
        instance = provision(case)
        if instance is None:
            return None
        given = cast(Mapping[str, object], case.get("given", {}))
        if given.get("subjectState", "ready") == "not-ready":
            return instance
        return instance if instance.seed(given) else None

    return run_in_process(document, subject, make)
