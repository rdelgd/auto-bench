"""The ``governance-decision`` and ``governance-ledger`` adapter for the hosted governance actor.

Routes follow Logical Assembly's ``reconstitute-governance-application`` design and its
messages 016, 018 and 024: each instance is served under ``<endpoint>/i/<instance id>``. A case
needs a fresh instance holding its ``given`` state. ``conformance_instance`` provisions one as
D-018 sets out (configuration, then three grants under the management bearer), this module
seeds it through the public calls, and the steps run against it.

D-018: a conformance run only ever manages ``conformance-`` instances. Every management call
goes through ``GovernanceInstance.manage``, which refuses any other instance, so a run can
never configure, grant or retire the real governance instance it shares a Worker with.
"""

from __future__ import annotations

import hashlib
import secrets
import urllib.parse
from collections.abc import Callable, Mapping, Sequence
from typing import Any, cast

from lasm_core import CaseObservation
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
CONFORMANCE_PREFIX = "conformance-"
# The grants a conformance instance is given, by the credential name the steps use (D-015: empty scope).
GRANT_OPERATIONS = {"decide": "governance.decide", "policy": "governance.policy.accept", "read": "governance.read"}
# Config revision 2 names a policy stream nothing ever accepts, which holds the instance not ready.
NOT_READY_CONFIG = {"revision": 2, "policy_streams": ["policy:never-accepted"]}
# lasm_core record names whose wire names differ, for replaying given policy events.
_WIRE_KEYS = {"policyId": "policy_id", "acceptedBy": "accepted_by", "validFrom": "valid_from"}


class GovernanceInstance:
    """One governance instance under test, at ``base`` (``<endpoint>/i/<instance id>``)."""

    def __init__(self, base: str, credentials: Mapping[str, str], timeout: float = 10.0) -> None:
        self.base = base.rstrip("/")
        self.instance_id = urllib.parse.unquote(self.base.rsplit("/i/", 1)[-1])
        self.credentials = dict(credentials)
        self.timeout = timeout

    def _guard_management(self) -> None:
        if not self.instance_id.startswith(CONFORMANCE_PREFIX):
            raise PermissionError(f"Refusing to manage {self.instance_id!r}: conformance runs manage only {CONFORMANCE_PREFIX}* instances (D-018).")

    def manage(self, path: str, body: Mapping[str, object]) -> bool:
        """A management PUT (``config``, ``grants/<id>``, ``applications/<id>``); True on 200."""
        self._guard_management()
        observed = http.call(f"{self.base}/manage/{path}", "PUT", self._bearer("management"), OUTCOMES, body, timeout=self.timeout)
        return observed["outcome"] == "ok"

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
            self._guard_management()
            app = urllib.parse.quote(str(payload.get("application_id", "")), safe="")
            return http.call(f"{self.base}/manage/applications/{app}", "PUT", bearer, OUTCOMES, payload, raw, self.timeout)
        if name == "read-stream":
            stream = urllib.parse.quote(str(payload.get("stream_id", "")), safe="")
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
    observations: list[CaseObservation] | None = None,
) -> list[CaseResult]:
    """Run a governance fixture file, one fresh instance per case.

    ``provision`` returns a granted, empty instance for the case, or ``None`` when it can't
    (the case is then cannot-tell). Seeding isn't recorded; with ``observations``, every
    fixture step is.
    """

    def make(case: Mapping[str, object]) -> GovernanceInstance | None:
        instance = provision(case)
        if instance is None:
            return None
        given = cast(Mapping[str, object], case.get("given", {}))
        if not instance.seed(given):
            return None
        if given.get("subjectState", "ready") == "not-ready" and not instance.manage("config", NOT_READY_CONFIG):
            return None
        return instance

    if observations is not None:
        from .record import recording

        return run_in_process(document, subject, recording(make, observations))
    return run_in_process(document, subject, make)


def conformance_instance(
    endpoint: str,
    management_bearer: str,
    instance_id: str,
    subject_application_id: str = "auto-bench-conformance",
    timeout: float = 20.0,
) -> GovernanceInstance | None:
    """Provision a fresh, empty, ready conformance instance as D-018 sets out, or ``None``.

    The decide, policy and read credentials are generated here and sent only as SHA-256
    digests; they live in memory for the run and are never written anywhere.
    """
    if not instance_id.startswith(CONFORMANCE_PREFIX):
        raise PermissionError(f"Conformance instance ids start with {CONFORMANCE_PREFIX!r}; got {instance_id!r} (D-018).")
    credentials = {name: secrets.token_urlsafe(32) for name in GRANT_OPERATIONS}
    instance = GovernanceInstance(f"{endpoint.rstrip('/')}/i/{instance_id}", {**credentials, "management": management_bearer}, timeout)
    if not instance.manage("config", {"revision": 1, "policy_streams": []}):
        return None
    for index, (name, operation) in enumerate(GRANT_OPERATIONS.items()):
        grant = {
            "grant_id": f"g{index}",
            "subject_application_id": subject_application_id,
            "audience_application_id": instance_id,
            "operation": operation,
            "scope": [],
            "revision": 1,
            "credential_sha256": hashlib.sha256(credentials[name].encode()).hexdigest(),
        }
        if not instance.manage(f"grants/g{index}", grant):
            return None
    return instance
