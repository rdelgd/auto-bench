"""World-ledger semantics: governance event types, the policy aggregate, and the rule projection.

The ledger itself keeps order, durability, idempotency, and attribution, and treats an
event's type, schema version, and data as opaque. This module decides what those events
mean. Adapters read events back as ``RecordedEvent`` values, pass them in, and append what
an aggregate returns; event ids, positions, envelope metadata, and concurrency stay with
the adapter. Nothing here consults a clock: event times are carried as data.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Literal, NotRequired, TypeAlias, TypedDict, cast, get_args

from ._json_schema import finding, json_equal, shape_findings
from ._schema_ledger import EVENT_DATA_DEFINITIONS, LEDGER_DEFINITIONS
from .domain import JsonValue, ValidationFinding, ValidationResult, validation_result

LedgerEventType: TypeAlias = Literal[
    "policy.accepted",
    "decision.made",
    "application.removed",
    "evidence.recorded",
    "verdict.recorded",
    "verdict.invalidated",
    "invalidation.retracted",
    "conformance.observed",
    "conformance.judged",
]
PolicyDecision: TypeAlias = Literal["allow", "deny"]
DecisionBasis: TypeAlias = Literal["rule", "unknown-action", "unknown-application", "no-rule"]

LEDGER_EVENT_TYPES: tuple[LedgerEventType, ...] = get_args(LedgerEventType)
LEDGER_EVENT_SCHEMA_VERSIONS: Mapping[LedgerEventType, tuple[int, ...]] = {
    event_type: tuple(sorted(version for known, version in EVENT_DATA_DEFINITIONS if known == event_type))
    for event_type in LEDGER_EVENT_TYPES
}

# The bindings and actions a first-slice policy may govern. Binding records replace this
# when policies become statements about concepts.
FIRST_SLICE_BINDINGS: Mapping[str, tuple[str, ...]] = {
    "paseo-core": ("application.teardown", "agent.retire", "workspace.delete"),
}

_POLICY_ACCEPTED_VERSION = 1


class LedgerEventRef(TypedDict):
    """Cites a recorded event by its stream and its version within that stream."""

    streamId: str
    streamVersion: int


class PolicyAcceptedData(TypedDict):
    policyId: str
    binding: str
    action: str
    decision: PolicyDecision
    reason: NotRequired[str]
    acceptedBy: str


class DecisionMadeData(TypedDict):
    decisionId: str
    applicationId: str
    action: str
    resource: Mapping[str, JsonValue]
    requestedBy: str
    requestedAt: str
    decision: PolicyDecision
    basis: DecisionBasis
    reason: NotRequired[str]
    policy: NotRequired[LedgerEventRef]
    projectionPosition: NotRequired[int]
    traceId: NotRequired[str]


class RemovalApproval(TypedDict):
    decisionId: NotRequired[str]
    bypassed: NotRequired[bool]
    required: NotRequired[bool]


class ApplicationRemovedData(TypedDict):
    applicationId: str
    removedAt: str
    removedBy: NotRequired[str]
    approval: NotRequired[RemovalApproval]
    registered: bool


class NewEvent(TypedDict):
    """An event an aggregate asks the adapter to append."""

    type: LedgerEventType
    schemaVersion: int
    data: PolicyAcceptedData


class RecordedEvent(TypedDict):
    """An event as read back from the ledger; ``type`` is open because the ledger holds other types."""

    streamId: str
    streamVersion: int
    type: str
    schemaVersion: int
    data: JsonValue


class AcceptPolicy(TypedDict):
    policyId: str
    binding: str
    action: str
    decision: PolicyDecision
    reason: NotRequired[str]
    acceptedBy: str


class PolicyCommandResult(TypedDict):
    accepted: bool
    events: Sequence[NewEvent]
    findings: Sequence[ValidationFinding]


class DecisionRuleRecord(TypedDict):
    binding: str
    action: str
    decision: PolicyDecision
    reason: NotRequired[str]
    policyId: str
    policy: LedgerEventRef


class DecisionRuleProjection(TypedDict):
    rules: Sequence[DecisionRuleRecord]
    findings: Sequence[ValidationFinding]


def policy_stream_id(policy_id: str) -> str:
    return f"policy:{policy_id}"


def application_stream_id(application_id: str) -> str:
    return f"application:{application_id}"


# Governance's ledger event ids (D-016): readable keys, deterministic from what the event
# records. They are safe without secrecy because rastro scopes event ids to the stream and only
# governance holds append grants for these event types on policy and application streams.


def policy_event_id(policy_id: str, stream_version: int) -> str:
    """``policy:<policyId>:<streamVersion>``, for the ``policy.accepted`` at that stream version."""
    return f"policy:{policy_id}:{stream_version}"


def decision_event_id(decision_id: str) -> str:
    """``decision:<decisionId>``; a repeated decision id is the same event, recorded once."""
    return f"decision:{decision_id}"


def removal_event_id(application_id: str, lifecycle_revision: int) -> str:
    """``removal:<applicationId>:<revision>``, for the lifecycle revision that retired the application."""
    return f"removal:{application_id}:{lifecycle_revision}"


def _is_version(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _data_findings(event_type: object, schema_version: object, data: object, path: str) -> list[ValidationFinding] | None:
    """Shape findings for supported data under ``path``, or ``None`` when the type or version is unsupported."""
    if not isinstance(event_type, str) or not _is_version(schema_version):
        return None
    definition = EVENT_DATA_DEFINITIONS.get((event_type, cast(int, schema_version)))
    if definition is None:
        return None
    findings = shape_findings({"$ref": f"#/$defs/{definition}"}, data, path, LEDGER_DEFINITIONS)
    if event_type == "verdict.recorded" and isinstance(data, Mapping):
        return _address_reason_findings(data, path, findings)
    return findings


def _address_reason_findings(data: Mapping[str, object], path: str, findings: list[ValidationFinding]) -> list[ValidationFinding]:
    # The schema's if/then/else carries the reason rule; restate its findings at the reason itself.
    reason_path = f"{path}.cannotTellReason"
    addressed: list[ValidationFinding] = []
    for item in findings:
        if item["code"] == "format.missing_property" and item["path"] == reason_path:
            addressed.append(finding("verdict.reason_required", reason_path, "A cannot-tell verdict requires a cannotTellReason."))
        elif item["code"] == "format.invalid_value" and item["path"] == path and "cannotTellReason" in data and data.get("verdict") != "cannot-tell":
            addressed.append(finding("verdict.reason_not_allowed", reason_path, "Only a cannot-tell verdict may carry a cannotTellReason."))
        else:
            addressed.append(item)
    return addressed


def _unsupported_message(event_type: object, schema_version: object) -> str:
    if event_type in LEDGER_EVENT_TYPES:
        return f"Unsupported schema version {schema_version!r} for {event_type}."
    return f"Unsupported ledger event type: {event_type!r}"


def validate_ledger_event_data(event_type: str, schema_version: int, data: object) -> ValidationResult:
    """Check event data against the schema for its type and version. Shape only; no business rules."""
    findings = _data_findings(event_type, schema_version, data, "data")
    if findings is None:
        path = "schemaVersion" if event_type in LEDGER_EVENT_TYPES else "type"
        return validation_result([finding("ledger.unsupported_event", path, _unsupported_message(event_type, schema_version))])
    return validation_result(findings)


def _policy_content(data: Mapping[str, object]) -> tuple[object, ...]:
    # The accepter is not content: re-accepting the same rule under another name changes nothing.
    return (data["binding"], data["action"], data["decision"], data.get("reason"))


def _read_policy_stream(past_events: Sequence[RecordedEvent], findings: list[ValidationFinding]) -> Mapping[str, object] | None:
    current: Mapping[str, object] | None = None
    for index, event in enumerate(past_events):
        path = f"pastEvents[{index}]"
        event_type, version = event["type"], event["schemaVersion"]
        # Version 2 is an edition, read by decide_policy_edition; to this aggregate it stays unsupported.
        readable = event_type == "policy.accepted" and _is_version(version) and version == 1
        data_findings = _data_findings(event_type, version, event["data"], f"{path}.data") if readable else None
        if data_findings is None:
            findings.append(finding("policy.unsupported_event", path, _unsupported_message(event_type, version)))
        elif data_findings:
            findings.append(finding("policy.unsupported_event", path, f"Unreadable {event_type} data: {data_findings[0]['message']}"))
        else:
            current = cast(Mapping[str, object], event["data"])
    return current


def decide_policy(past_events: Sequence[RecordedEvent], command: AcceptPolicy) -> PolicyCommandResult:
    """Decide whether to accept a policy, given the events already on its stream.

    Returns one ``policy.accepted`` event to append, or every applicable rejection. The
    adapter appends at the stream version it read; on a conflict it re-reads and decides again.
    """
    findings: list[ValidationFinding] = []
    current = _read_policy_stream(past_events, findings)

    shape = _data_findings("policy.accepted", _POLICY_ACCEPTED_VERSION, command, "command")
    assert shape is not None
    if shape:
        return {"accepted": False, "events": [], "findings": [*findings, *shape]}

    binding, action, policy_id = command["binding"], command["action"], command["policyId"]
    actions = FIRST_SLICE_BINDINGS.get(binding)
    if actions is None:
        findings.append(finding("policy.invalid_binding", "command.binding", f"Unknown binding: {binding}"))
    elif action not in actions:
        findings.append(finding("policy.invalid_action", "command.action", f"Unknown {binding} action: {action}"))
    if policy_id != f"{binding}.{action}":
        findings.append(finding("policy.id_mismatch", "command.policyId", f"Policy id must be {binding}.{action}."))
    if not command["acceptedBy"].strip():
        findings.append(finding("fixture.required", "command.acceptedBy", "A non-empty value is required."))
    if command["decision"] == "deny" and not command.get("reason", "").strip():
        findings.append(finding("policy.reason_required", "command.reason", "A deny decision requires a reason."))
    if current is not None and all(json_equal(left, right) for left, right in zip(_policy_content(current), _policy_content(command))):
        findings.append(finding("policy.unchanged", "command", f"Policy {policy_id} already has this accepted content."))
    if findings:
        return {"accepted": False, "events": [], "findings": findings}

    data: PolicyAcceptedData = {
        "policyId": policy_id,
        "binding": binding,
        "action": action,
        "decision": command["decision"],
        "acceptedBy": command["acceptedBy"],
    }
    if "reason" in command:
        data["reason"] = command["reason"]
    return {
        "accepted": True,
        "events": [{"type": "policy.accepted", "schemaVersion": _POLICY_ACCEPTED_VERSION, "data": data}],
        "findings": [],
    }


def _readable_event_data(event: RecordedEvent, index: int, findings: list[ValidationFinding]) -> bool:
    """Whether a projection can read an event's data; reports why not under ``events[index]``."""
    path = f"events[{index}]"
    data_findings = _data_findings(event["type"], event["schemaVersion"], event["data"], f"{path}.data")
    if data_findings is None:
        findings.append(finding("ledger.unsupported_event", f"{path}.schemaVersion", _unsupported_message(event["type"], event["schemaVersion"])))
        return False
    if data_findings:
        findings.append(finding(
            "ledger.invalid_event_data",
            f"{path}.data",
            "; ".join(f"{item['path']}: {item['message']}" for item in data_findings),
        ))
        return False
    return True


def project_decision_rules(events: Sequence[RecordedEvent]) -> DecisionRuleProjection:
    """Fold ``policy.accepted`` events, in ledger order, into the current rule per (binding, action).

    Other event types are ignored, and so are policy editions (``policy.accepted`` version 2),
    which ``project_policy_editions`` owns. A policy event that cannot be read contributes no
    rule and is reported; adapters must not rewrite their rule table while findings are present.
    """
    findings: list[ValidationFinding] = []
    rules: dict[tuple[str, str], DecisionRuleRecord] = {}
    for index, event in enumerate(events):
        if event["type"] != "policy.accepted" or _is_edition(event):
            continue
        if not _readable_event_data(event, index, findings):
            continue
        data = cast(PolicyAcceptedData, event["data"])
        rule: DecisionRuleRecord = {
            "binding": data["binding"],
            "action": data["action"],
            "decision": data["decision"],
            "policyId": data["policyId"],
            "policy": {"streamId": event["streamId"], "streamVersion": event["streamVersion"]},
        }
        if "reason" in data:
            rule["reason"] = data["reason"]
        rules[(data["binding"], data["action"])] = rule
    return {"rules": [rules[key] for key in sorted(rules)], "findings": findings}


# --- Policy editions (policy.accepted version 2) and request decisions ---------------------

DecisionBasisV2: TypeAlias = Literal["rule", "unknown-action", "unknown-application", "no-rule", "missing-fact"]
TermOperator: TypeAlias = Literal["eq", "ne", "lt", "le", "gt", "ge"]
ApplicationState: TypeAlias = Literal["active", "suspended", "retired"]

# Bindings whose policies are jurisdiction-scoped editions rather than first-slice rules. A
# request names their actions qualified, ``<binding>.<action>``.
EDITION_BINDINGS: Mapping[str, tuple[str, ...]] = {
    "pinekin": ("permit.issue",),
}

_POLICY_EDITION_VERSION = 2
_DECISION_V2 = 2
_KNOWN_APPLICATION_STATES = ("active", "suspended")
# Reasons reproduced verbatim from the frozen Django decider (lasm-nuveris@ff18f2c, decisions.py).
_UNKNOWN_ACTION_REASON = (
    "Unknown action '{action}'. The control plane only approves application.teardown, agent.retire, and workspace.delete."
)
_UNKNOWN_APPLICATION_REASON = "Application is not registered with the control plane."
_NO_RULE_REASON = "The control plane has no approval rule for this action."


class TermCondition(TypedDict):
    fact: str
    op: TermOperator
    value: JsonValue


class PolicyTerms(TypedDict):
    allowWhen: Sequence[TermCondition]
    denyReason: str


class AcceptPolicyEdition(TypedDict):
    policyId: str
    binding: str
    action: str
    jurisdiction: str
    authority: str
    edition: int
    validFrom: int
    supersedes: NotRequired[int]
    terms: PolicyTerms
    text: str
    acceptedBy: str


PolicyEditionData: TypeAlias = AcceptPolicyEdition


class NewEditionEvent(TypedDict):
    type: Literal["policy.accepted"]
    schemaVersion: int
    data: PolicyEditionData


class PolicyEditionResult(TypedDict):
    accepted: bool
    events: Sequence[NewEditionEvent]
    findings: Sequence[ValidationFinding]


class PolicyEditionRecord(TypedDict):
    edition: int
    validFrom: int
    supersedes: NotRequired[int]
    authority: str
    terms: PolicyTerms
    text: str
    policy: LedgerEventRef


class EditionPolicy(TypedDict):
    policyId: str
    binding: str
    action: str
    jurisdiction: str
    editions: Sequence[PolicyEditionRecord]


class PolicyEditionProjection(TypedDict):
    policies: Sequence[EditionPolicy]
    findings: Sequence[ValidationFinding]


class ApplicationRecord(TypedDict):
    """An application as governance knows it from Paseo's lifecycle delivery (D-014)."""

    applicationId: str
    state: ApplicationState


class DecisionRequest(TypedDict):
    decisionId: str
    applicationId: str
    action: str
    resource: Mapping[str, JsonValue]
    requestedBy: str
    requestedAt: str
    citedPolicy: NotRequired[LedgerEventRef]
    traceId: NotRequired[str]


class DecisionMadeDataV2(TypedDict):
    decisionId: str
    applicationId: str
    action: str
    resource: Mapping[str, JsonValue]
    requestedBy: str
    requestedAt: str
    decision: PolicyDecision
    basis: DecisionBasisV2
    reason: NotRequired[str]
    policy: NotRequired[LedgerEventRef]
    projectionPosition: NotRequired[int]
    traceId: NotRequired[str]
    citedPolicy: NotRequired[LedgerEventRef]
    stale: NotRequired[bool]


class DecisionEvent(TypedDict):
    """The ``decision.made`` event to record: version 1 for first-slice rules, version 2 otherwise."""

    type: Literal["decision.made"]
    schemaVersion: int
    data: DecisionMadeDataV2


def _is_edition(event: RecordedEvent) -> bool:
    return event["type"] == "policy.accepted" and _is_version(event["schemaVersion"]) and event["schemaVersion"] == _POLICY_EDITION_VERSION


def _comparable(op: object, value: object) -> bool:
    if isinstance(value, bool) or isinstance(value, str):
        return op in ("eq", "ne")
    return isinstance(value, (int, float))


def _terms_findings(terms: PolicyTerms, path: str) -> list[ValidationFinding]:
    findings: list[ValidationFinding] = []
    if not terms["denyReason"].strip():
        findings.append(finding("policy.reason_required", f"{path}.denyReason", "An edition's terms need a deny reason."))
    for index, condition in enumerate(terms["allowWhen"]):
        if not condition["fact"].strip():
            findings.append(finding("policy.invalid_terms", f"{path}.allowWhen[{index}].fact", "A condition names a fact."))
        if not _comparable(condition["op"], condition["value"]):
            findings.append(finding(
                "policy.invalid_terms",
                f"{path}.allowWhen[{index}]",
                "Booleans and strings compare with eq or ne; numbers with any operator; nothing else is comparable.",
            ))
    return findings


def _read_edition_stream(past_events: Sequence[RecordedEvent], findings: list[ValidationFinding]) -> PolicyEditionData | None:
    current: PolicyEditionData | None = None
    for index, event in enumerate(past_events):
        path = f"pastEvents[{index}]"
        data_findings = _data_findings(event["type"], event["schemaVersion"], event["data"], f"{path}.data") if _is_edition(event) else None
        if data_findings is None:
            findings.append(finding("policy.unsupported_event", path, _unsupported_message(event["type"], event["schemaVersion"])))
        elif data_findings:
            findings.append(finding("policy.unsupported_event", path, f"Unreadable {event['type']} data: {data_findings[0]['message']}"))
        else:
            current = cast(PolicyEditionData, event["data"])
    return current


def decide_policy_edition(past_events: Sequence[RecordedEvent], command: AcceptPolicyEdition) -> PolicyEditionResult:
    """Decide whether to accept a policy edition, given the events already on its stream.

    An edition supersedes exactly the stream's current edition (none on an empty stream), is
    numbered one past it, and does not take effect before it. ``authority`` is recorded, not
    enforced (D-012). The adapter appends at the stream version it read; on a conflict it
    re-reads and decides again.
    """
    findings: list[ValidationFinding] = []
    current = _read_edition_stream(past_events, findings)
    shape = _data_findings("policy.accepted", _POLICY_EDITION_VERSION, command, "command")
    assert shape is not None
    if shape:
        return {"accepted": False, "events": [], "findings": [*findings, *shape]}

    binding, action, jurisdiction = command["binding"], command["action"], command["jurisdiction"]
    actions = EDITION_BINDINGS.get(binding)
    if actions is None:
        hint = " Its policies are first-slice rules; use decide_policy." if binding in FIRST_SLICE_BINDINGS else ""
        findings.append(finding("policy.invalid_binding", "command.binding", f"Not an edition-scoped binding: {binding}.{hint}"))
    elif action not in actions:
        findings.append(finding("policy.invalid_action", "command.action", f"Unknown {binding} action: {action}"))
    if not jurisdiction.strip():
        findings.append(finding("fixture.required", "command.jurisdiction", "A non-empty value is required."))
    if command["policyId"] != f"{binding}.{action}.{jurisdiction}":
        findings.append(finding("policy.id_mismatch", "command.policyId", f"Policy id must be {binding}.{action}.{jurisdiction}."))
    for field in ("authority", "text", "acceptedBy"):
        if not command[field].strip():
            findings.append(finding("fixture.required", f"command.{field}", "A non-empty value is required."))
    findings.extend(_terms_findings(command["terms"], "command.terms"))
    if current is None:
        if "supersedes" in command:
            findings.append(finding("policy.stale_supersession", "command.supersedes", "The stream has no edition to supersede."))
        if command["edition"] != 1:
            findings.append(finding("policy.edition_sequence", "command.edition", "The first edition is edition 1."))
    else:
        if command.get("supersedes") != current["edition"]:
            findings.append(finding("policy.stale_supersession", "command.supersedes", f"The current edition is {current['edition']}; an edition must supersede it."))
        if command["edition"] != current["edition"] + 1:
            findings.append(finding("policy.edition_sequence", "command.edition", f"The next edition is {current['edition'] + 1}."))
        if command["validFrom"] < current["validFrom"]:
            findings.append(finding("policy.valid_from_regressed", "command.validFrom", f"An edition cannot take effect before the one it supersedes (tick {current['validFrom']})."))
    if findings:
        return {"accepted": False, "events": [], "findings": findings}
    return {
        "accepted": True,
        "events": [{"type": "policy.accepted", "schemaVersion": _POLICY_EDITION_VERSION, "data": cast(PolicyEditionData, dict(command))}],
        "findings": [],
    }


def project_policy_editions(events: Sequence[RecordedEvent]) -> PolicyEditionProjection:
    """Fold policy editions, in ledger order, into each policy's edition history.

    Other event types and version 1 policies are ignored. An edition that cannot be read is
    skipped and reported, as ``project_decision_rules`` does.
    """
    findings: list[ValidationFinding] = []
    policies: dict[str, EditionPolicy] = {}
    for index, event in enumerate(events):
        if not _is_edition(event) or not _readable_event_data(event, index, findings):
            continue
        data = cast(PolicyEditionData, event["data"])
        record: PolicyEditionRecord = {
            "edition": data["edition"],
            "validFrom": data["validFrom"],
            "authority": data["authority"],
            "terms": data["terms"],
            "text": data["text"],
            "policy": {"streamId": event["streamId"], "streamVersion": event["streamVersion"]},
        }
        if "supersedes" in data:
            record["supersedes"] = data["supersedes"]
        policy = policies.setdefault(data["policyId"], {
            "policyId": data["policyId"],
            "binding": data["binding"],
            "action": data["action"],
            "jurisdiction": data["jurisdiction"],
            "editions": [],
        })
        cast(list[PolicyEditionRecord], policy["editions"]).append(record)
    return {"policies": [policies[key] for key in sorted(policies)], "findings": findings}


def _holds(condition: TermCondition, fact: JsonValue) -> bool:
    op, value = condition["op"], condition["value"]
    if op == "eq":
        return json_equal(fact, value)
    if op == "ne":
        return not json_equal(fact, value)
    left, right = cast(float, fact), cast(float, value)
    return {"lt": left < right, "le": left <= right, "gt": left > right, "ge": left >= right}[op]


def _fact_problem(condition: TermCondition, facts: Mapping[str, JsonValue]) -> str | None:
    name = condition["fact"]
    if name not in facts:
        return f"The request is missing the fact {name}."
    fact, value = facts[name], condition["value"]
    if isinstance(value, bool):
        matches = isinstance(fact, bool)
    elif isinstance(value, (int, float)):
        matches = isinstance(fact, (int, float)) and not isinstance(fact, bool)
    else:
        matches = isinstance(fact, str)
    return None if matches else f"The fact {name} has the wrong type."


def _resolve_action(action: str) -> tuple[str, str] | None:
    """The (binding, action) a request names: bare first-slice actions, or qualified edition actions."""
    if action in FIRST_SLICE_BINDINGS["paseo-core"]:
        return "paseo-core", action
    binding, _, rest = action.partition(".")
    if rest in EDITION_BINDINGS.get(binding, ()):
        return binding, rest
    return None


def decide_request(
    rules: DecisionRuleProjection,
    editions: PolicyEditionProjection,
    applications: Sequence[ApplicationRecord],
    request: DecisionRequest,
    projection_position: int | None = None,
) -> DecisionEvent:
    """Decide a governance request from projected policy: allow, or deny with a basis.

    Checks run in the frozen Django order: the action, the application, then the rule. First-
    slice actions are decided by their rule; edition-scoped actions by the latest edition of
    ``<binding>.<action>.<resource.jurisdiction>`` valid at ``resource.world_tick``, evaluated
    against ``resource.facts``. A missing or mistyped fact fails closed. ``stale`` reports
    whether the policy event the request cited is the one that decided.
    """
    data: DecisionMadeDataV2 = {
        "decisionId": request["decisionId"],
        "applicationId": request["applicationId"],
        "action": request["action"],
        "resource": request["resource"],
        "requestedBy": request["requestedBy"],
        "requestedAt": request["requestedAt"],
        "decision": "deny",
        "basis": "no-rule",
    }
    version = 1
    deciding: LedgerEventRef | None = None
    resolved = _resolve_action(request["action"])
    known = any(app["applicationId"] == request["applicationId"] and app["state"] in _KNOWN_APPLICATION_STATES for app in applications)
    if resolved is None:
        data["basis"], data["reason"] = "unknown-action", _UNKNOWN_ACTION_REASON.format(action=request["action"])
    elif not known:
        data["basis"], data["reason"] = "unknown-application", _UNKNOWN_APPLICATION_REASON
    elif resolved[0] in FIRST_SLICE_BINDINGS:
        rule = next((item for item in rules["rules"] if (item["binding"], item["action"]) == resolved), None)
        if rule is None:
            data["reason"] = _NO_RULE_REASON
        else:
            deciding = rule["policy"]
            data["basis"], data["decision"] = "rule", rule["decision"]
            if rule["decision"] == "deny":
                data["reason"] = rule.get("reason", "").strip() or _NO_RULE_REASON
    else:
        version = _DECISION_V2
        resource = request["resource"]
        jurisdiction, tick, facts = resource.get("jurisdiction"), resource.get("world_tick"), resource.get("facts", {})
        if not isinstance(jurisdiction, str) or not jurisdiction:
            data["basis"], data["reason"] = "missing-fact", "The request is missing resource.jurisdiction."
        elif not isinstance(tick, int) or isinstance(tick, bool):
            data["basis"], data["reason"] = "missing-fact", "The request is missing an integer resource.world_tick."
        elif not isinstance(facts, Mapping):
            data["basis"], data["reason"] = "missing-fact", "resource.facts must be an object."
        else:
            policy_id = f"{resolved[0]}.{resolved[1]}.{jurisdiction}"
            policy = next((item for item in editions["policies"] if item["policyId"] == policy_id), None)
            in_force = [edition for edition in (policy["editions"] if policy else []) if edition["validFrom"] <= tick]
            if not in_force:
                data["reason"] = f"No {resolved[0]} {resolved[1]} policy is in force for {jurisdiction} at tick {tick}."
            else:
                edition = in_force[-1]
                deciding = edition["policy"]
                problems = [problem for condition in edition["terms"]["allowWhen"] if (problem := _fact_problem(condition, facts))]
                if problems:
                    data["basis"], data["reason"] = "missing-fact", problems[0]
                elif all(_holds(condition, facts[condition["fact"]]) for condition in edition["terms"]["allowWhen"]):
                    data["basis"], data["decision"] = "rule", "allow"
                else:
                    data["basis"], data["reason"] = "rule", edition["terms"]["denyReason"]
    if deciding is not None:
        data["policy"] = deciding
    if projection_position is not None:
        data["projectionPosition"] = projection_position
    if "traceId" in request:
        data["traceId"] = request["traceId"]
    if "citedPolicy" in request:
        version = _DECISION_V2
        data["citedPolicy"] = request["citedPolicy"]
        data["stale"] = deciding is None or not (
            deciding["streamId"] == request["citedPolicy"]["streamId"] and deciding["streamVersion"] == request["citedPolicy"]["streamVersion"]
        )
    return {"type": "decision.made", "schemaVersion": version, "data": data}
