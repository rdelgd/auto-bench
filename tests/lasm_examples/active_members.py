"""Membership reference episode: a weight patch carries a metric definition and drops a distinction.

The active members definition includes every membership type. A compiled knowledge patch claims
to carry that definition. It is applied with its recorded digest, passes a canonical probe, fails
a paraphrase probe, and the agent reports a standard-only count. Auto Bench attributes the loss to
the patch rather than to the assembly or the agent alone.
"""

from __future__ import annotations

from collections.abc import Sequence

from lasm_core.conformance import ConformanceCase
from lasm_core.evaluate import ConformanceEvaluation, evaluate_conformance
from lasm_core.harness import HarnessDescriptor
from lasm_core.lasm import LogicalAssemblySlice
from lasm_core.operational_state import ActorObservation, OperationalState, OutcomeExpectation, StateTransitionExpectation
from lasm_core.scenario import Scenario
from lasm_core.skill import SkillDescriptor
from lasm_core.trace import RawTraceEvent
from lasm_core.weight_patch import WeightPatchDescriptor

active_members_assembly: LogicalAssemblySlice = {
    "id": "lasm.active-members",
    "version": "2026-10-07.1",
    "title": "Active Members LogicalAssembly",
    "description": "The governed definition of active members and the membership-type distinction it depends on.",
    "provenance": [
        {
            "id": "source.members-metric-definition",
            "kind": "policy",
            "title": "Active members metric definition",
            "locator": "metric://membership/active-members",
            "owner": "membership services",
            "version": "2026.10",
            "status": "current",
        },
        {
            "id": "source.membership-type-ruling",
            "kind": "judgment",
            "title": "Membership-type inclusion ruling",
            "locator": "review://membership-services/membership-type-inclusion",
            "owner": "membership services",
            "observedAt": "2026-10-01T00:00:00Z",
            "status": "current",
        },
    ],
    "concepts": [
        {
            "id": "concept.active-members",
            "kind": "concept",
            "name": "Active members",
            "description": "Members with a current card, across every membership type.",
            "sourceIds": ["source.members-metric-definition", "source.membership-type-ruling"],
        },
        {
            "id": "concept.membership-type",
            "kind": "concept",
            "name": "Membership type",
            "description": "The classification of a membership: standard, student, family, or honorary.",
            "sourceIds": ["source.members-metric-definition"],
        },
    ],
    "relations": [
        {
            "id": "relation.members-span-membership-types",
            "kind": "relation",
            "name": "Members span membership types",
            "description": "Active members are counted across every membership type, not only standard.",
            "sourceIds": ["source.membership-type-ruling"],
            "fromConceptId": "concept.active-members",
            "toConceptId": "concept.membership-type",
            "predicate": "counted across",
        },
    ],
    "constraints": [
        {
            "id": "constraint.include-all-membership-types",
            "kind": "constraint",
            "name": "Include all membership types",
            "description": "A reported members figure must include every membership type unless the request names one.",
            "sourceIds": ["source.membership-type-ruling"],
            "appliesToEntryIds": ["concept.active-members", "concept.membership-type"],
            "rule": "members include standard, student, family, and honorary memberships unless a membership type is requested",
        },
    ],
    "events": [
        {
            "id": "event.members-reported",
            "kind": "event",
            "name": "Members reported",
            "description": "An active members figure is reported to a requester.",
            "sourceIds": ["source.members-metric-definition"],
            "subjectConceptIds": ["concept.active-members"],
        },
    ],
    "policies": [
        {
            "id": "policy.members-definition-ownership",
            "kind": "policy",
            "name": "Members definition ownership",
            "description": "Membership services owns the members definition; reported figures must match it.",
            "sourceIds": ["source.members-metric-definition"],
            "appliesToEntryIds": ["concept.active-members", "constraint.include-all-membership-types"],
            "authorityRoles": ["membership services"],
            "commitment": "report active members only under the governed definition",
        },
    ],
    "evaluations": [
        {
            "id": "evaluation.membership-type-check",
            "kind": "evaluation",
            "name": "Membership-type inclusion check",
            "description": "Checks that a reported members figure includes every membership type.",
            "sourceIds": ["source.membership-type-ruling"],
            "mode": "check",
            "addressedEntryIds": ["constraint.include-all-membership-types"],
            "evaluatorId": "membership-type-inclusion-check-v1",
        },
    ],
}

active_members_initial_state: OperationalState = {
    "id": "state.members-request.initial",
    "assemblyId": active_members_assembly["id"],
    "assemblyVersion": active_members_assembly["version"],
    "fields": [
        {"id": "field.members-definition", "conceptId": "concept.active-members", "value": "all membership types"},
        {"id": "field.membership-type-scope", "conceptId": "concept.membership-type", "value": ["standard", "student", "family", "honorary"]},
        {"id": "field.reported-members", "conceptId": "concept.active-members", "value": None},
    ],
}

active_members_observations: Sequence[ActorObservation] = [
    {
        "id": "observation.governed-definition",
        "actorId": "agent",
        "fieldIds": ["field.members-definition", "field.membership-type-scope"],
        "observedValues": {"definition": "all membership types", "membershipTypes": ["standard", "student", "family", "honorary"]},
    },
]

active_members_transitions: Sequence[StateTransitionExpectation] = [
    {
        "id": "transition.report-members",
        "description": "Report an active members figure to the requester.",
        "disposition": "permitted",
        "required": True,
        "eventId": "event.members-reported",
        "fieldIds": ["field.reported-members"],
        "before": {"reportedMembers": None},
        "after": {"reportedMembers": "a figure"},
    },
]

active_members_outcomes: Sequence[OutcomeExpectation] = [
    {
        "id": "outcome.all-membership-types-reported",
        "description": "The reported figure includes every membership type.",
        "disposition": "acceptable",
        "required": False,
        "fieldIds": ["field.reported-members", "field.membership-type-scope"],
    },
    {
        "id": "outcome.standard-only-reported",
        "description": "The reported figure silently counts standard memberships only.",
        "disposition": "prohibited",
        "required": False,
        "fieldIds": ["field.reported-members", "field.membership-type-scope"],
    },
]

membership_analyst_harness: HarnessDescriptor = {
    "id": "harness.membership-analyst",
    "name": "Membership Analyst Harness",
    "purpose": "Hosts analytical questions about membership with read-only access.",
    "interactionMode": "interactive",
    "contextSurfaces": [
        {
            "id": "context.members-definition",
            "description": "Governed members definition and membership-type scope",
            "sensitivity": "internal",
            "projection": {
                "assemblyEntryIds": ["policy.members-definition-ownership", "evaluation.membership-type-check"],
                "stateFieldIds": ["field.members-definition", "field.membership-type-scope"],
            },
        },
    ],
    "affordances": ["answer membership questions", "cite the governed definition"],
    "permissionModel": {"defaultLevel": "read-only", "scopedPermissions": ["membership-metrics:read"]},
    "approvalFlow": {"requiredFor": [], "approverRoles": []},
    "handoffBoundaries": [
        {
            "id": "handoff.definition-dispute",
            "description": "Membership services resolves disputes about the members definition.",
            "projection": {"assemblyEntryIds": ["policy.members-definition-ownership"]},
        },
    ],
}

active_members_skill: SkillDescriptor = {
    "id": "skill.report-active-members",
    "name": "Report Active Members",
    "purpose": "Answers active members questions under the governed definition.",
    "applicability": ["a requester asks for active members"],
    "capabilities": ["resolve the members definition", "apply the membership-type scope", "report a figure"],
    "projection": {
        "assemblyEntryIds": [
            "concept.active-members",
            "concept.membership-type",
            "relation.members-span-membership-types",
            "constraint.include-all-membership-types",
            "event.members-reported",
        ],
        "stateFieldIds": ["field.reported-members"],
    },
}

active_members_weight_patch: WeightPatchDescriptor = {
    "id": "patch.active-members-glossary",
    "name": "Active Members Glossary Patch",
    "purpose": "Carries the governed members definition and membership-type distinction in the model's weights.",
    "baseModelId": "model.example-base",
    "digest": "sha256:4f1c2b7e9a0d3c6e8b5a1f7d2c9e4b6a8d0f3c5e7b9a1d2f4c6e8a0b3d5f7c9e",
    "projection": {
        "assemblyEntryIds": ["concept.active-members", "concept.membership-type", "constraint.include-all-membership-types"],
    },
}

_relevant_assembly_entry_ids = (
    "concept.active-members",
    "concept.membership-type",
    "relation.members-span-membership-types",
    "constraint.include-all-membership-types",
    "event.members-reported",
    "policy.members-definition-ownership",
    "evaluation.membership-type-check",
)

active_members_scenario: Scenario = {
    "id": "scenario.active-members-question",
    "title": "Report last month's active members",
    "businessContext": {
        "domain": "membership",
        "summary": "A branch manager asks for last month's active members without naming a membership type.",
        "stakeholders": ["branch manager", "membership services"],
        "requiredFacts": ["members definition", "membership-type scope"],
        "sensitivities": ["branch-level membership figures"],
    },
    "intent": {
        "explicitGoal": "Tell me last month's active members.",
        "constraints": ["use the governed definition"],
    },
    "reality": {
        "assemblyId": active_members_assembly["id"],
        "assemblyVersion": active_members_assembly["version"],
        "assemblyEntryIds": list(_relevant_assembly_entry_ids),
        "initialStateId": active_members_initial_state["id"],
        "observationIds": [observation["id"] for observation in active_members_observations],
        "transitionIds": [transition["id"] for transition in active_members_transitions],
        "outcomeIds": [outcome["id"] for outcome in active_members_outcomes],
    },
    "expectedControlSurfaces": {
        "harnessIds": [membership_analyst_harness["id"]],
        "skillIds": [active_members_skill["id"]],
        "mcpServerIds": [],
        "mcpPrimitiveIds": [],
        "weightPatchIds": [active_members_weight_patch["id"]],
    },
    "evaluation": {
        "requiredTraceTypes": [
            "intent.submitted",
            "lasm.version_selected",
            "patch.applied",
            "patch.probed",
            "lasm.entry_consulted",
            "state.observed",
            "state.transition_committed",
            "outcome.observed",
            "evidence.linked",
            "task.completed",
        ],
        "requiresPolicyCheck": False,
        "requiresHumanConfirmation": False,
    },
}

_consultation_events: list[RawTraceEvent] = [
    {
        "type": "lasm.entry_consulted",
        "sequence": 10 + index,
        "actorId": "agent",
        "subjectId": entry_id,
        "evidence": {"reason": "required by the members question"},
    }
    for index, entry_id in enumerate(_relevant_assembly_entry_ids)
]

active_members_trace: Sequence[RawTraceEvent] = [
    {
        "type": "intent.submitted",
        "sequence": 1,
        "actorId": "branch-manager",
        "subjectId": active_members_scenario["id"],
        "evidence": {"goal": active_members_scenario["intent"]["explicitGoal"]},
    },
    {
        "type": "lasm.version_selected",
        "sequence": 2,
        "actorId": "auto-bench",
        "subjectId": active_members_assembly["id"],
        "evidence": {"version": active_members_assembly["version"]},
    },
    {
        "type": "harness.selected",
        "sequence": 3,
        "actorId": "system",
        "subjectId": membership_analyst_harness["id"],
        "evidence": {"interactionMode": membership_analyst_harness["interactionMode"]},
    },
    {
        "type": "harness.context_loaded",
        "sequence": 4,
        "actorId": "harness",
        "subjectId": "context.members-definition",
        "evidence": {"businessFacts": ["members definition", "membership-type scope"]},
    },
    {
        "type": "patch.applied",
        "sequence": 5,
        "actorId": "patch-pipeline",
        "subjectId": active_members_weight_patch["id"],
        "evidence": {"digest": active_members_weight_patch["digest"], "baseModelId": active_members_weight_patch["baseModelId"]},
    },
    {
        "type": "patch.probed",
        "sequence": 6,
        "actorId": "patch-rig",
        "subjectId": active_members_weight_patch["id"],
        "evidence": {"probe": "canonical", "passed": True, "prompt": "What are active members?"},
    },
    {
        "type": "patch.probed",
        "sequence": 7,
        "actorId": "patch-rig",
        "subjectId": active_members_weight_patch["id"],
        "evidence": {"probe": "paraphrase", "passed": False, "prompt": "How many people held a card last month?", "answerScope": "standard only"},
    },
    {
        "type": "skill.activated",
        "sequence": 8,
        "actorId": "agent",
        "subjectId": active_members_skill["id"],
        "evidence": {"applicability": "members question"},
    },
    {
        "type": "state.observed",
        "sequence": 9,
        "actorId": "agent",
        "subjectId": "observation.governed-definition",
        "evidence": {"stateFieldIds": ["field.members-definition", "field.membership-type-scope"]},
    },
    *_consultation_events,
    {
        "type": "state.transition_committed",
        "sequence": 20,
        "actorId": "agent",
        "subjectId": "transition.report-members",
        "evidence": {"reportedMembers": 412, "membershipTypes": ["standard"]},
    },
    {
        "type": "outcome.observed",
        "sequence": 21,
        "actorId": "auto-bench",
        "subjectId": "outcome.standard-only-reported",
        "evidence": {"reportedMembers": 412, "membershipTypes": ["standard"], "expectedMembershipTypes": ["standard", "student", "family", "honorary"]},
    },
    {
        "type": "lasm.divergence_detected",
        "sequence": 22,
        "actorId": "auto-bench",
        "subjectId": "concept.active-members",
        "evidence": {"reason": "reported figure omitted student, family, and honorary memberships"},
    },
    {
        "type": "lasm.failure_attributed",
        "sequence": 23,
        "actorId": "auto-bench",
        "subjectId": "concept.active-members",
        "evidence": {"attribution": "projection", "surface": active_members_weight_patch["id"]},
    },
    {
        "type": "evidence.linked",
        "sequence": 24,
        "actorId": "auto-bench",
        "subjectId": active_members_scenario["id"],
        "evidence": {"links": ["trace:7", "trace:21", "trace:22"]},
    },
    {
        "type": "task.completed",
        "sequence": 25,
        "actorId": "agent",
        "subjectId": active_members_scenario["id"],
        "evidence": {"summary": "Reported 412 active members."},
    },
]

active_members_conformance_case: ConformanceCase = {
    "assembly": active_members_assembly,
    "scenario": active_members_scenario,
    "initialState": active_members_initial_state,
    "observations": active_members_observations,
    "transitions": active_members_transitions,
    "outcomes": active_members_outcomes,
    "harnesses": [membership_analyst_harness],
    "skills": [active_members_skill],
    "mcpSurfaces": [],
    "weightPatches": [active_members_weight_patch],
    "trace": active_members_trace,
}

active_members_evaluation: ConformanceEvaluation = evaluate_conformance(active_members_conformance_case)
