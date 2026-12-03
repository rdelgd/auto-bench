"""In-process conformance subjects: reference implementations of a stack API over ``lasm_core``.

``InProcessGovernance`` answers the governance application's wire format (snake_case, final for
M1 in Logical Assembly's ``reconstitute-governance-application`` design) by calling
``decide_policy``, ``decide_policy_edition``, the two policy projections and ``decide_request``.
The ``governance-decision`` fixtures run against it in the same process and against the
hosted governance actor over the network, so the two are held to the same answers. It keeps
its state in memory and performs no I/O.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from typing import cast

from .conformance_fixtures import FixtureCall, Observation
from .domain import JsonValue
from .ledger import (
    AcceptPolicy,
    AcceptPolicyEdition,
    ApplicationRecord,
    DecisionRequest,
    LedgerEventRef,
    RecordedEvent,
    decide_policy,
    decide_policy_edition,
    decide_request,
    policy_stream_id,
    project_decision_rules,
    project_policy_editions,
)

__all__ = ["InProcessGovernance"]

# Wire names that differ from lasm_core's record names; every other key is the same word.
_COMMAND_KEYS = {
    "policy_id": "policyId",
    "accepted_by": "acceptedBy",
    "valid_from": "validFrom",
}
_REQUIRED_DECIDE_STRINGS = ("decision_id", "application_id", "action", "requested_by", "requested_at")
_REJECTED_CREDENTIALS = ("none", "wrong")


def _wire_ref(ref: LedgerEventRef) -> dict[str, JsonValue]:
    return {"stream_id": ref["streamId"], "stream_version": ref["streamVersion"]}


def _record_ref(value: object) -> LedgerEventRef | None:
    if not isinstance(value, Mapping) or set(value) != {"stream_id", "stream_version"}:
        return None
    stream_id, version = value["stream_id"], value["stream_version"]
    if not isinstance(stream_id, str) or not isinstance(version, int) or isinstance(version, bool):
        return None
    return {"streamId": stream_id, "streamVersion": version}


class InProcessGovernance:
    """One governance instance, seeded from a fixture case's ``given``.

    Credentials ``none`` and ``wrong`` are refused as unauthorized; any other named credential
    stands for a valid grant. ``projection_position`` is ``null``: nothing here is indexed.
    """

    def __init__(self, given: Mapping[str, object] | None = None) -> None:
        given = given or {}
        self.events: list[RecordedEvent] = [cast(RecordedEvent, dict(event)) for event in cast(Sequence[Mapping[str, object]], given.get("events", []))]
        self.applications: list[ApplicationRecord] = [
            {"applicationId": cast(str, app["application_id"]), "state": cast(ApplicationRecord, app)["state"]}
            for app in cast(Sequence[Mapping[str, object]], given.get("applications", []))
        ]
        self.ready = given.get("subjectState", "ready") == "ready"
        self.decisions: dict[str, dict[str, JsonValue]] = {}

    @classmethod
    def for_case(cls, case: Mapping[str, object]) -> InProcessGovernance:
        return cls(cast(Mapping[str, object], case.get("given", {})))

    def __call__(self, call: FixtureCall) -> Observation:
        if call.get("credential") in _REJECTED_CREDENTIALS:
            return {"outcome": "unauthorized"}
        if not self.ready:
            return {"outcome": "unavailable"}
        if "rawBody" in call:
            try:
                body = json.loads(call["rawBody"])
            except ValueError:
                return {"outcome": "invalid"}
        else:
            body = call["input"]
        if not isinstance(body, Mapping):
            return {"outcome": "invalid"}
        if call["call"] == "decide":
            return self.decide(body)
        if call["call"] == "accept-policy":
            return self.accept_policy(body)
        return {"outcome": "unsupported"}

    def accept_policy(self, body: Mapping[str, JsonValue]) -> Observation:
        command = {_COMMAND_KEYS.get(key, key): value for key, value in body.items()}
        policy_id = command.get("policyId")
        if not isinstance(policy_id, str):
            return {"outcome": "invalid"}
        stream_id = policy_stream_id(policy_id)
        stream = [event for event in self.events if event["streamId"] == stream_id]
        if "jurisdiction" in command:
            result = decide_policy_edition(stream, cast(AcceptPolicyEdition, command))
            events: Sequence[Mapping[str, object]] = result["events"]
            accepted, findings = result["accepted"], result["findings"]
        else:
            plain = decide_policy(stream, cast(AcceptPolicy, command))
            events, accepted, findings = plain["events"], plain["accepted"], plain["findings"]
        if not accepted:
            return {"outcome": "invalid", "body": {"accepted": False, "findings": cast(JsonValue, [dict(item) for item in findings])}}
        (event,) = events
        recorded: RecordedEvent = {
            "streamId": stream_id,
            "streamVersion": len(stream) + 1,
            "type": cast(str, event["type"]),
            "schemaVersion": cast(int, event["schemaVersion"]),
            "data": cast(JsonValue, dict(cast(Mapping[str, JsonValue], event["data"]))),
        }
        self.events.append(recorded)
        return {"outcome": "ok", "body": {"accepted": True, "stream_id": stream_id, "stream_version": recorded["streamVersion"]}}

    def decide(self, body: Mapping[str, JsonValue]) -> Observation:
        if any(not isinstance(body.get(key), str) or not body[key] for key in _REQUIRED_DECIDE_STRINGS):
            return {"outcome": "invalid"}
        if not isinstance(body.get("resource"), Mapping) or ("trace_id" in body and not isinstance(body["trace_id"], str)):
            return {"outcome": "invalid"}
        decision_id = cast(str, body["decision_id"])
        if decision_id in self.decisions:
            return {"outcome": "ok", "body": self.decisions[decision_id]}
        request: DecisionRequest = {
            "decisionId": decision_id,
            "applicationId": cast(str, body["application_id"]),
            "action": cast(str, body["action"]),
            "resource": cast(Mapping[str, JsonValue], body["resource"]),
            "requestedBy": cast(str, body["requested_by"]),
            "requestedAt": cast(str, body["requested_at"]),
        }
        if "cited_policy" in body:
            cited = _record_ref(body["cited_policy"])
            if cited is None:
                return {"outcome": "invalid"}
            request["citedPolicy"] = cited
        if "trace_id" in body:
            request["traceId"] = cast(str, body["trace_id"])
        data = decide_request(project_decision_rules(self.events), project_policy_editions(self.events), self.applications, request)["data"]
        answer: dict[str, JsonValue] = {"decision_id": decision_id, "decision": data["decision"], "basis": data["basis"]}
        if "reason" in data:
            answer["reason"] = data["reason"]
        if "policy" in data:
            answer["policy"] = _wire_ref(data["policy"])
        answer["projection_position"] = None
        if "stale" in data:
            answer["stale"] = data["stale"]
        self.decisions[decision_id] = answer
        return {"outcome": "ok", "body": answer}
