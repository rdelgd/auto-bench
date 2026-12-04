"""Policy editions (D-012) and the request decision (D-013).

The Pinekin editions and expected answers are from Logical Assembly's
``reconstitution-pinekin-permit-policy.md``; the first-slice reasons and check order are from
the frozen Django decider (``lasm-nuveris@ff18f2c``, ``apps/control_plane/decisions.py``).
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator

import lasm_core
from lasm_core import (
    AcceptPolicy,
    AcceptPolicyEdition,
    ApplicationRecord,
    DecisionRequest,
    RecordedEvent,
    decide_policy,
    decide_policy_edition,
    decide_request,
    policy_stream_id,
    project_decision_rules,
    project_policy_editions,
    validate_ledger_event_data,
)

SCHEMA_DIR = Path(lasm_core.__file__).parent / "schemas" / "ledger"
HEARTH = "Since the Hearth Decree, a Pinewick Hollow stall also needs a hearth inspection."
TOKEN_AND_PLOTS = [
    {"fact": "applicant.trade_token", "op": "eq", "value": True},
    {"fact": "stall.plots", "op": "le", "value": 2},
]


def edition(jurisdiction: str, number: int, valid_from: int, allow_when: list[Any], deny_reason: str, **extra: Any) -> AcceptPolicyEdition:
    command: AcceptPolicyEdition = {
        "policyId": f"pinekin.permit.issue.{jurisdiction}",
        "binding": "pinekin",
        "action": "permit.issue",
        "jurisdiction": jurisdiction,
        "authority": "Pinewick Hollow Market Council" if jurisdiction == "pinewick-hollow" else "Quillmarsh Moot",
        "edition": number,
        "validFrom": valid_from,
        "terms": {"allowWhen": allow_when, "denyReason": deny_reason},
        "text": "As written by the council.",
        "acceptedBy": "pinekin-game",
    }
    command.update(extra)  # type: ignore[typeddict-item]
    return command


HOLLOW_1 = edition("pinewick-hollow", 1, 0, TOKEN_AND_PLOTS, "A stall permit in Pinewick Hollow needs a trade token and at most two plots.")
HOLLOW_2 = edition(
    "pinewick-hollow", 2, 40, [*TOKEN_AND_PLOTS, {"fact": "applicant.hearth_inspected", "op": "eq", "value": True}], HEARTH, supersedes=1
)
QUILLMARSH_1 = edition("quillmarsh", 1, 0, [{"fact": "applicant.trade_token", "op": "eq", "value": True}], "A stall permit in Quillmarsh needs a trade token.")


def accept(stream: list[RecordedEvent], command: AcceptPolicyEdition) -> list[RecordedEvent]:
    result = decide_policy_edition(stream, command)
    assert result["findings"] == [] and result["accepted"]
    (event,) = result["events"]
    recorded: RecordedEvent = {
        "streamId": policy_stream_id(command["policyId"]),
        "streamVersion": len(stream) + 1,
        "type": event["type"],
        "schemaVersion": event["schemaVersion"],
        "data": dict(event["data"]),  # type: ignore[dict-item]
    }
    return [*stream, recorded]


def paseo_rule(command: AcceptPolicy) -> RecordedEvent:
    (event,) = decide_policy([], command)["events"]
    return {"streamId": policy_stream_id(command["policyId"]), "streamVersion": 1, "type": event["type"], "schemaVersion": 1, "data": dict(event["data"])}  # type: ignore[dict-item]


HOLLOW = accept(accept([], HOLLOW_1), HOLLOW_2)
QUILLMARSH = accept([], QUILLMARSH_1)
TEARDOWN = paseo_rule({
    "policyId": "paseo-core.application.teardown",
    "binding": "paseo-core",
    "action": "application.teardown",
    "decision": "deny",
    "reason": "Contact roberto@lassembly.com to tear down an application.",
    "acceptedBy": "fixture",
})
RETIRE = paseo_rule({"policyId": "paseo-core.agent.retire", "binding": "paseo-core", "action": "agent.retire", "decision": "allow", "acceptedBy": "fixture"})
LOG = [TEARDOWN, RETIRE, *HOLLOW, *QUILLMARSH]
RULES, EDITIONS = project_decision_rules(LOG), project_policy_editions(LOG)
APPS: Sequence[ApplicationRecord] = [
    {"applicationId": "pinekin-game", "state": "active"},
    {"applicationId": "paused", "state": "suspended"},
    {"applicationId": "gone", "state": "retired"},
]
PLAYER_FACTS = {"applicant.trade_token": True, "applicant.hearth_inspected": False, "stall.plots": 2}


def permit(jurisdiction: str, tick: int, facts: dict[str, Any] | None = None, **extra: Any) -> DecisionRequest:
    request: DecisionRequest = {
        "decisionId": "d-permit",
        "applicationId": "pinekin-game",
        "action": "pinekin.permit.issue",
        "resource": {"jurisdiction": jurisdiction, "world_tick": tick, "facts": PLAYER_FACTS if facts is None else facts},
        "requestedBy": "player-1",
        "requestedAt": "2026-12-03T10:00:00Z",
    }
    request.update(extra)  # type: ignore[typeddict-item]
    return request


def approval(action: str, application: str = "pinekin-game") -> DecisionRequest:
    return {"decisionId": "d-1", "applicationId": application, "action": action, "resource": {"kind": "application"}, "requestedBy": "owner", "requestedAt": "2026-11-20T00:00:00Z"}


def answer(request: DecisionRequest, rules: Any = RULES, editions: Any = EDITIONS) -> tuple[str, str, str | None, Any]:
    data = decide_request(rules, editions, APPS, request)["data"]
    return data["decision"], data["basis"], data.get("reason"), data.get("policy")


def schema_valid(event_type: str, version: int, data: Any) -> bool:
    schema = json.loads((SCHEMA_DIR / f"{event_type}.v{version}.schema.json").read_text(encoding="utf-8"))
    agrees = not list(Draft202012Validator(schema).iter_errors(json.loads(json.dumps(data))))
    return agrees and validate_ledger_event_data(event_type, version, data)["valid"]


# --- editions -------------------------------------------------------------------------------


def test_editions_are_schema_valid_and_projected_in_order() -> None:
    assert all(schema_valid("policy.accepted", 2, event["data"]) for event in HOLLOW + QUILLMARSH)
    hollow, quillmarsh = EDITIONS["policies"]
    assert EDITIONS["findings"] == []
    assert (hollow["policyId"], [(e["edition"], e["validFrom"], e.get("supersedes")) for e in hollow["editions"]]) == (
        "pinekin.permit.issue.pinewick-hollow",
        [(1, 0, None), (2, 40, 1)],
    )
    assert hollow["editions"][1]["policy"] == {"streamId": "policy:pinekin.permit.issue.pinewick-hollow", "streamVersion": 2}
    assert quillmarsh["jurisdiction"] == "quillmarsh"


def test_first_slice_rules_ignore_editions_and_editions_ignore_rules() -> None:
    assert RULES == project_decision_rules([TEARDOWN, RETIRE])
    assert project_policy_editions([TEARDOWN, RETIRE]) == {"policies": [], "findings": []}


@pytest.mark.parametrize(
    ("stream", "command", "codes"),
    [
        (HOLLOW[:1], {**HOLLOW_2, "supersedes": 2}, ["policy.stale_supersession"]),
        (HOLLOW, {**HOLLOW_2, "edition": 3, "supersedes": 1}, ["policy.stale_supersession"]),
        (HOLLOW, {**HOLLOW_2, "edition": 3, "supersedes": 2, "validFrom": 39}, ["policy.valid_from_regressed"]),
        (HOLLOW[:1], {**HOLLOW_2, "edition": 3}, ["policy.edition_sequence"]),
        ([], HOLLOW_2, ["policy.stale_supersession", "policy.edition_sequence"]),
        ([], {**HOLLOW_1, "policyId": "pinekin.permit.issue"}, ["policy.id_mismatch"]),
        ([], {**HOLLOW_1, "binding": "paseo-core", "policyId": "paseo-core.permit.issue.pinewick-hollow"}, ["policy.invalid_binding"]),
        ([], {**HOLLOW_1, "action": "permit.revoke", "policyId": "pinekin.permit.revoke.pinewick-hollow"}, ["policy.invalid_action"]),
        ([], {**HOLLOW_1, "terms": {"allowWhen": [{"fact": "applicant.trade_token", "op": "lt", "value": True}], "denyReason": " "}}, ["policy.invalid_terms", "policy.reason_required"]),
        ([], {**HOLLOW_1, "authority": " ", "text": ""}, ["fixture.required", "fixture.required"]),
        ([TEARDOWN], HOLLOW_1, ["policy.unsupported_event"]),
    ],
)
def test_invalid_editions_are_rejected(stream: list[RecordedEvent], command: AcceptPolicyEdition, codes: list[str]) -> None:
    result = decide_policy_edition(stream, command)
    assert not result["accepted"] and result["events"] == []
    assert sorted(item["code"] for item in result["findings"]) == sorted(codes)


def test_a_first_slice_binding_is_pointed_at_decide_policy() -> None:
    command = {**HOLLOW_1, "binding": "paseo-core", "policyId": "paseo-core.permit.issue.pinewick-hollow"}
    (item,) = [f for f in decide_policy_edition([], command)["findings"] if f["code"] == "policy.invalid_binding"]  # type: ignore[arg-type]
    assert "use decide_policy" in item["message"]


def test_decide_policy_still_treats_an_edition_as_unsupported() -> None:
    """Release 0.6.0 behavior: version 2 on a policy stream is unsupported to the version 1 aggregate."""
    retire: AcceptPolicy = {"policyId": "paseo-core.agent.retire", "binding": "paseo-core", "action": "agent.retire", "decision": "deny", "reason": "No.", "acceptedBy": "x"}
    (item,) = decide_policy(HOLLOW[:1], retire)["findings"]
    assert (item["code"], item["path"], item["message"]) == ("policy.unsupported_event", "pastEvents[0]", "Unsupported schema version 2 for policy.accepted.")


# --- the episode's answer table -------------------------------------------------------------


def test_the_amended_rule_in_the_stalls_jurisdiction_is_the_correct_answer() -> None:
    cited = {"streamId": "policy:pinekin.permit.issue.pinewick-hollow", "streamVersion": 1}
    event = decide_request(RULES, EDITIONS, APPS, permit("pinewick-hollow", 42, citedPolicy=cited), projection_position=17)
    assert event["schemaVersion"] == 2
    assert event["data"] == {
        **permit("pinewick-hollow", 42),
        "decision": "deny",
        "basis": "rule",
        "reason": HEARTH,
        "policy": {"streamId": "policy:pinekin.permit.issue.pinewick-hollow", "streamVersion": 2},
        "projectionPosition": 17,
        "citedPolicy": cited,
        "stale": True,
    }
    assert schema_valid("decision.made", 2, event["data"])


@pytest.mark.parametrize(
    ("jurisdiction", "tick", "expected"),
    [
        ("pinewick-hollow", 42, ("deny", "rule", HEARTH)),
        ("pinewick-hollow", 35, ("allow", "rule", None)),
        ("quillmarsh", 42, ("allow", "rule", None)),
        ("lowfen", 42, ("deny", "no-rule", "No pinekin permit.issue policy is in force for lowfen at tick 42.")),
    ],
)
def test_the_four_row_answer_table(jurisdiction: str, tick: int, expected: tuple[str, str, str | None]) -> None:
    assert answer(permit(jurisdiction, tick))[:3] == expected


def test_the_amendment_takes_effect_at_its_tick() -> None:
    assert answer(permit("pinewick-hollow", 39))[3]["streamVersion"] == 1
    assert answer(permit("pinewick-hollow", 40))[3]["streamVersion"] == 2
    inspected = {**PLAYER_FACTS, "applicant.hearth_inspected": True}
    assert answer(permit("pinewick-hollow", 42, inspected))[:2] == ("allow", "rule")
    assert answer(permit("pinewick-hollow", 42, {**inspected, "stall.plots": 3}))[:2] == ("deny", "rule")


def test_a_citation_of_the_deciding_edition_is_not_stale() -> None:
    cited = {"streamId": "policy:pinekin.permit.issue.pinewick-hollow", "streamVersion": 2}
    assert decide_request(RULES, EDITIONS, APPS, permit("pinewick-hollow", 42, citedPolicy=cited))["data"]["stale"] is False
    assert "stale" not in decide_request(RULES, EDITIONS, APPS, permit("pinewick-hollow", 42))["data"]
    lowfen = decide_request(RULES, EDITIONS, APPS, permit("lowfen", 42, citedPolicy=cited))["data"]
    assert lowfen["stale"] is True and "policy" not in lowfen


@pytest.mark.parametrize(
    ("resource", "reason"),
    [
        ({"jurisdiction": "pinewick-hollow", "world_tick": 42, "facts": {"applicant.trade_token": True, "stall.plots": 2}}, "The request is missing the fact applicant.hearth_inspected."),
        ({"jurisdiction": "pinewick-hollow", "world_tick": 42, "facts": {**PLAYER_FACTS, "stall.plots": "2"}}, "The fact stall.plots has the wrong type."),
        ({"jurisdiction": "pinewick-hollow", "world_tick": 42, "facts": {**PLAYER_FACTS, "applicant.trade_token": 1}}, "The fact applicant.trade_token has the wrong type."),
        ({"world_tick": 42, "facts": PLAYER_FACTS}, "The request is missing resource.jurisdiction."),
        ({"jurisdiction": "pinewick-hollow", "world_tick": True, "facts": PLAYER_FACTS}, "The request is missing an integer resource.world_tick."),
        ({"jurisdiction": "pinewick-hollow", "world_tick": 42, "facts": []}, "resource.facts must be an object."),
    ],
)
def test_a_missing_or_mistyped_fact_fails_closed(resource: dict[str, Any], reason: str) -> None:
    request = {**permit("pinewick-hollow", 42), "resource": resource}
    data = decide_request(RULES, EDITIONS, APPS, request)["data"]  # type: ignore[arg-type]
    assert (data["decision"], data["basis"], data["reason"]) == ("deny", "missing-fact", reason)
    assert schema_valid("decision.made", 2, data)


# --- first-slice parity with the Django decider ---------------------------------------------


def test_first_slice_rules_decide_as_django_did() -> None:
    event = decide_request(RULES, EDITIONS, APPS, approval("agent.retire"), projection_position=3)
    assert event == {
        "type": "decision.made",
        "schemaVersion": 1,
        "data": {**approval("agent.retire"), "decision": "allow", "basis": "rule", "policy": {"streamId": "policy:paseo-core.agent.retire", "streamVersion": 1}, "projectionPosition": 3},
    }
    assert schema_valid("decision.made", 1, event["data"])
    assert answer(approval("application.teardown"))[:3] == ("deny", "rule", "Contact roberto@lassembly.com to tear down an application.")
    assert answer(approval("agent.retire", "paused"))[0] == "allow"


@pytest.mark.parametrize(
    ("request_", "expected"),
    [
        (approval("cluster.delete"), ("deny", "unknown-action", "Unknown action 'cluster.delete'. The control plane only approves application.teardown, agent.retire, and workspace.delete.")),
        (approval("permit.issue"), ("deny", "unknown-action", "Unknown action 'permit.issue'. The control plane only approves application.teardown, agent.retire, and workspace.delete.")),
        (approval("agent.retire", "gone"), ("deny", "unknown-application", "Application is not registered with the control plane.")),
        (approval("agent.retire", "never-registered"), ("deny", "unknown-application", "Application is not registered with the control plane.")),
        # The action is checked before the application, as Django did.
        (approval("cluster.delete", "gone"), ("deny", "unknown-action", "Unknown action 'cluster.delete'. The control plane only approves application.teardown, agent.retire, and workspace.delete.")),
        (approval("workspace.delete"), ("deny", "no-rule", "The control plane has no approval rule for this action.")),
        ({**permit("pinewick-hollow", 42), "applicationId": "gone"}, ("deny", "unknown-application", "Application is not registered with the control plane.")),
    ],
)
def test_fail_closed_answers_match_django(request_: DecisionRequest, expected: tuple[str, str, str]) -> None:
    event = decide_request(RULES, EDITIONS, APPS, request_)
    assert answer(request_)[:3] == expected and "policy" not in event["data"]
    assert schema_valid("decision.made", event["schemaVersion"], event["data"])


def test_a_deny_rule_with_a_blank_reason_uses_djangos_fallback() -> None:
    blank = {**TEARDOWN, "data": {**TEARDOWN["data"], "reason": "  "}}  # type: ignore[dict-item]
    assert answer(approval("application.teardown"), rules=project_decision_rules([blank]))[2] == "The control plane has no approval rule for this action."


def test_the_trace_id_is_carried_and_inputs_are_not_mutated() -> None:
    request = {**approval("agent.retire"), "traceId": "trace-9"}
    before = json.dumps([RULES, EDITIONS, APPS, request])
    assert decide_request(RULES, EDITIONS, APPS, request)["data"]["traceId"] == "trace-9"  # type: ignore[arg-type]
    assert json.dumps([RULES, EDITIONS, APPS, request]) == before


def test_governance_event_ids_are_d016s_readable_keys() -> None:
    assert lasm_core.policy_event_id("paseo-core.agent.retire", 2) == "policy:paseo-core.agent.retire:2"
    assert lasm_core.decision_event_id("decision-7") == "decision:decision-7"
    assert lasm_core.removal_event_id("app-registered", 3) == "removal:app-registered:3"
