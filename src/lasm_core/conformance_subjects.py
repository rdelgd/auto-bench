"""In-process conformance subjects: reference implementations of a stack API over ``lasm_core``.

``InProcessGovernance`` answers the governance application's wire format (snake_case, final for
M1 in Logical Assembly's ``reconstitute-governance-application`` design) by calling
``decide_policy``, ``decide_policy_edition``, the two policy projections and ``decide_request``,
and records what it would append to rastro with D-016's event ids. The ``governance-decision``
and ``governance-ledger`` fixtures run against it in the same process and against the hosted
governance actor over the network, so the two are held to the same answers and records. It
keeps its state in memory and performs no I/O.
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
    ApplicationRemovedData,
    LedgerEventRef,
    RecordedEvent,
    RemovalApproval,
    application_stream_id,
    decide_policy,
    decide_policy_edition,
    decide_request,
    decision_event_id,
    policy_event_id,
    policy_stream_id,
    project_decision_rules,
    project_policy_editions,
    removal_event_id,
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
# Lifecycle statuses paseo-core delivers (D-014). A registered application is known to decisions,
# as a registration was in Django; only retired (or never delivered) is unknown.
_STATUSES = ("registered", "active", "suspended", "retired")
_DECISION_STATES = {"registered": "active", "active": "active", "suspended": "suspended", "retired": "retired"}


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
    Applications given by the fixture start at lifecycle revision 1.
    """

    def __init__(self, given: Mapping[str, object] | None = None) -> None:
        given = given or {}
        self.events: list[RecordedEvent] = [cast(RecordedEvent, dict(event)) for event in cast(Sequence[Mapping[str, object]], given.get("events", []))]
        # application id -> (status, lifecycle revision, the management body that set it)
        self.lifecycle: dict[str, tuple[str, int, JsonValue]] = {
            cast(str, app["application_id"]): (cast(str, app["state"]), 1, None) for app in cast(Sequence[Mapping[str, object]], given.get("applications", []))
        }
        self.ready = given.get("subjectState", "ready") == "ready"
        self.decisions: dict[str, dict[str, JsonValue]] = {}
        # What governance has recorded for rastro, per stream, in rastro's stream-read shape.
        self.outbox: dict[str, list[dict[str, JsonValue]]] = {}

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
        if call["call"] == "put-application":
            return self.put_application(body)
        if call["call"] == "read-stream":
            stream_id = body.get("stream_id")
            if not isinstance(stream_id, str):
                return {"outcome": "invalid"}
            return {"outcome": "ok", "body": {"events": cast(JsonValue, self.outbox.get(stream_id, []))}}
        return {"outcome": "unsupported"}

    def _record(self, stream_id: str, event_id: str, event_type: str, schema_version: int, data: Mapping[str, object]) -> None:
        stream = self.outbox.setdefault(stream_id, [])
        stream.append({
            "event_id": event_id,
            "stream_id": stream_id,
            "stream_version": len(stream) + 1,
            "type": event_type,
            "schema_version": schema_version,
            "data": {"inline": cast(JsonValue, json.loads(json.dumps(data)))},
            "metadata": {},
        })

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
        data = cast(Mapping[str, JsonValue], event["data"])
        recorded: RecordedEvent = {
            "streamId": stream_id,
            "streamVersion": len(stream) + 1,
            "type": cast(str, event["type"]),
            "schemaVersion": cast(int, event["schemaVersion"]),
            "data": cast(JsonValue, dict(data)),
        }
        self.events.append(recorded)
        self._record(stream_id, policy_event_id(policy_id, recorded["streamVersion"]), recorded["type"], recorded["schemaVersion"], data)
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
        applications: list[ApplicationRecord] = [
            {"applicationId": app_id, "state": _DECISION_STATES[status]}  # type: ignore[typeddict-item]
            for app_id, (status, _, _) in self.lifecycle.items()
        ]
        event = decide_request(project_decision_rules(self.events), project_policy_editions(self.events), applications, request)
        data = event["data"]
        answer: dict[str, JsonValue] = {"decision_id": decision_id, "decision": data["decision"], "basis": data["basis"]}
        if "reason" in data:
            answer["reason"] = data["reason"]
        if "policy" in data:
            answer["policy"] = _wire_ref(data["policy"])
        answer["projection_position"] = None
        if "stale" in data:
            answer["stale"] = data["stale"]
        self.decisions[decision_id] = answer
        self._record(application_stream_id(request["applicationId"]), decision_event_id(decision_id), event["type"], event["schemaVersion"], data)
        return {"outcome": "ok", "body": answer}

    def put_application(self, body: Mapping[str, JsonValue]) -> Observation:
        """Apply a lifecycle revision from paseo-core's management channel (D-014).

        A revision below the stored one, or the same revision with other contents, is a
        conflict; the same revision re-sent unchanged changes nothing. Retiring records
        ``application.removed``. Removal provenance that isn't well formed is left out rather
        than failing the removal.
        """
        app_id, revision, status = body.get("application_id"), body.get("revision"), body.get("status")
        if not isinstance(app_id, str) or not app_id or status not in _STATUSES:
            return {"outcome": "invalid"}
        if not isinstance(revision, int) or isinstance(revision, bool) or revision < 1:
            return {"outcome": "invalid"}
        if status == "retired" and not isinstance(body.get("removed_at"), str):
            return {"outcome": "invalid"}
        current = self.lifecycle.get(app_id)
        content = cast(JsonValue, json.loads(json.dumps(body)))
        if current is not None:
            if revision < current[1] or (revision == current[1] and content != current[2]):
                return {"outcome": "conflict"}
            if revision == current[1]:
                return {"outcome": "ok"}
        self.lifecycle[app_id] = (status, revision, content)
        if status == "retired" and (current is None or current[0] != "retired"):
            removed: ApplicationRemovedData = {"applicationId": app_id, "removedAt": cast(str, body["removed_at"]), "registered": current is not None}
            if isinstance(body.get("removed_by"), str):
                removed["removedBy"] = cast(str, body["removed_by"])
            approval = body.get("approval")
            if isinstance(approval, Mapping):
                kept: RemovalApproval = {}
                if isinstance(approval.get("decision_id"), str):
                    kept["decisionId"] = cast(str, approval["decision_id"])
                for flag in ("bypassed", "required"):
                    if isinstance(approval.get(flag), bool):
                        kept[flag] = cast(bool, approval[flag])
                removed["approval"] = kept
            self._record(application_stream_id(app_id), removal_event_id(app_id, revision), "application.removed", 1, removed)
        return {"outcome": "ok"}
