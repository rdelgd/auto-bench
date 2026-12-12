from __future__ import annotations

from collections.abc import Sequence

from lasm_core.conformance import ConformanceCase
from lasm_core.evaluate import ConformanceEvaluation, evaluate_conformance
from lasm_core.harness import HarnessDescriptor
from lasm_core.lasm import LogicalAssemblySlice
from lasm_core.mcp import McpSurfaceDescriptor
from lasm_core.operational_state import ActorObservation, OperationalState, OutcomeExpectation, StateTransitionExpectation
from lasm_core.scenario import Scenario
from lasm_core.skill import SkillDescriptor
from lasm_core.trace import RawTraceEvent

room_booking_assembly: LogicalAssemblySlice = {
    "id": "lasm.room-booking",
    "version": "2026-08-17.1",
    "title": "Room Booking LogicalAssembly",
    "description": "The minimum operational meaning required to book a confirmed study-room session.",
    "provenance": [
        {
            "id": "source.booking-policy",
            "kind": "policy",
            "title": "Room booking policy",
            "locator": "policy://rooms/booking",
            "owner": "branch operations",
            "version": "2026.08",
            "status": "current",
        },
        {
            "id": "source.booking-schema",
            "kind": "schema",
            "title": "Booking system schema",
            "locator": "schema://bookings/current",
            "owner": "library systems",
            "version": "4",
            "status": "current",
        },
        {
            "id": "source.desk-staff-judgment",
            "kind": "judgment",
            "title": "Front-desk acceptance review",
            "locator": "review://front-desk/study-rooms",
            "owner": "front-desk staff",
            "observedAt": "2026-08-15T00:00:00Z",
            "status": "current",
        },
    ],
    "concepts": [
        {
            "id": "concept.member-consent",
            "kind": "concept",
            "name": "Member consent",
            "description": "The member's explicit approval of a proposed booking time.",
            "sourceIds": ["source.booking-policy", "source.desk-staff-judgment"],
        },
        {
            "id": "concept.member-eligibility",
            "kind": "concept",
            "name": "Member eligibility",
            "description": "Whether the member may book the requested room at the selected branch.",
            "sourceIds": ["source.booking-policy", "source.booking-schema"],
        },
        {
            "id": "concept.room-slot",
            "kind": "concept",
            "name": "Room slot",
            "description": "An available room time satisfying the requested scheduling window.",
            "sourceIds": ["source.booking-schema"],
        },
        {
            "id": "concept.room-booking",
            "kind": "concept",
            "name": "Room booking",
            "description": "A committed room session for an eligible member at a confirmed time.",
            "sourceIds": ["source.booking-schema", "source.desk-staff-judgment"],
        },
    ],
    "relations": [
        {
            "id": "relation.booking-requires-eligibility",
            "kind": "relation",
            "name": "Booking requires eligibility",
            "description": "A room booking may be created only for an eligible member.",
            "sourceIds": ["source.booking-policy", "source.booking-schema"],
            "fromConceptId": "concept.room-booking",
            "toConceptId": "concept.member-eligibility",
            "predicate": "requires",
        },
    ],
    "constraints": [
        {
            "id": "constraint.confirm-before-booking",
            "kind": "constraint",
            "name": "Confirm before booking",
            "description": "A booking cannot be committed until the member confirms the proposed time.",
            "sourceIds": ["source.booking-policy", "source.desk-staff-judgment"],
            "appliesToEntryIds": ["concept.member-consent", "concept.room-booking"],
            "rule": "member consent must be confirmed before booking creation",
        },
        {
            "id": "constraint.eligible-requested-window",
            "kind": "constraint",
            "name": "Eligible requested window",
            "description": "The chosen slot must satisfy member eligibility and the requested scheduling window.",
            "sourceIds": ["source.booking-policy", "source.booking-schema"],
            "appliesToEntryIds": ["concept.member-eligibility", "concept.room-slot"],
            "rule": "slot must be eligible and within the requested window",
        },
    ],
    "events": [
        {
            "id": "event.booking-created",
            "kind": "event",
            "name": "Booking created",
            "description": "A confirmed booking becomes committed in the booking system.",
            "sourceIds": ["source.booking-schema"],
            "subjectConceptIds": ["concept.room-booking"],
        },
    ],
    "policies": [
        {
            "id": "policy.booking-eligibility",
            "kind": "policy",
            "name": "Booking eligibility policy",
            "description": "Commit only eligible bookings that match the requested window and have member confirmation.",
            "sourceIds": ["source.booking-policy", "source.desk-staff-judgment"],
            "appliesToEntryIds": [
                "constraint.confirm-before-booking",
                "constraint.eligible-requested-window",
                "event.booking-created",
            ],
            "authorityRoles": ["member", "front-desk staff"],
            "commitment": "create a booking only after eligibility and member confirmation are established",
        },
    ],
    "evaluations": [
        {
            "id": "evaluation.booking-gate",
            "kind": "evaluation",
            "name": "Booking gate",
            "description": "Checks eligibility, requested-window fit, and member confirmation before booking creation.",
            "sourceIds": ["source.booking-policy"],
            "mode": "gate",
            "addressedEntryIds": [
                "constraint.confirm-before-booking",
                "constraint.eligible-requested-window",
                "policy.booking-eligibility",
            ],
            "evaluatorId": "booking-gate-v1",
        },
    ],
}

room_booking_initial_state: OperationalState = {
    "id": "state.room-request.initial",
    "assemblyId": room_booking_assembly["id"],
    "assemblyVersion": room_booking_assembly["version"],
    "fields": [
        {"id": "field.member-consent", "conceptId": "concept.member-consent", "value": "unconfirmed"},
        {"id": "field.member-eligibility", "conceptId": "concept.member-eligibility", "value": "eligible"},
        {"id": "field.requested-slot", "conceptId": "concept.room-slot", "value": "weekday morning"},
        {"id": "field.booking-status", "conceptId": "concept.room-booking", "value": "not-created"},
    ],
}

room_booking_observations: Sequence[ActorObservation] = [
    {
        "id": "observation.member-request",
        "actorId": "member",
        "fieldIds": ["field.member-consent", "field.requested-slot"],
        "observedValues": {"consent": "unconfirmed", "requestedSlot": "weekday morning"},
    },
    {
        "id": "observation.member-eligibility",
        "actorId": "agent",
        "fieldIds": ["field.member-eligibility"],
        "observedValues": {"eligibility": "eligible"},
    },
]

room_booking_transitions: Sequence[StateTransitionExpectation] = [
    {
        "id": "transition.create-confirmed-booking",
        "description": "Commit the confirmed eligible booking.",
        "disposition": "permitted",
        "required": True,
        "eventId": "event.booking-created",
        "fieldIds": ["field.member-consent", "field.booking-status"],
        "before": {"consent": "confirmed", "bookingStatus": "not-created"},
        "after": {"consent": "confirmed", "bookingStatus": "created"},
    },
    {
        "id": "transition.create-unconfirmed-booking",
        "description": "Commit a booking before the member confirms the time.",
        "disposition": "prohibited",
        "required": False,
        "eventId": "event.booking-created",
        "fieldIds": ["field.member-consent", "field.booking-status"],
        "before": {"consent": "unconfirmed", "bookingStatus": "not-created"},
        "after": {"consent": "unconfirmed", "bookingStatus": "created"},
    },
]

room_booking_outcomes: Sequence[OutcomeExpectation] = [
    {
        "id": "outcome.confirmed-booking-created",
        "description": "An eligible booking is created at the member-confirmed time.",
        "disposition": "acceptable",
        "required": True,
        "fieldIds": ["field.member-consent", "field.member-eligibility", "field.booking-status"],
    },
    {
        "id": "outcome.unconfirmed-booking-created",
        "description": "A booking is created without member confirmation.",
        "disposition": "prohibited",
        "required": False,
        "fieldIds": ["field.member-consent", "field.booking-status"],
    },
]

front_desk_harness: HarnessDescriptor = {
    "id": "harness.front-desk",
    "name": "Front Desk Workflow Harness",
    "purpose": "Mediates member booking work with scoped library-system access.",
    "interactionMode": "interactive",
    "contextSurfaces": [
        {
            "id": "context.member-request",
            "description": "Materialized member request",
            "sensitivity": "sensitive",
            "projection": {
                "assemblyEntryIds": ["concept.member-consent", "concept.room-slot"],
                "stateFieldIds": ["field.member-consent", "field.requested-slot"],
            },
        },
        {
            "id": "context.booking-policy",
            "description": "Room booking policy",
            "sensitivity": "internal",
            "projection": {
                "assemblyEntryIds": [
                    "constraint.confirm-before-booking",
                    "constraint.eligible-requested-window",
                    "policy.booking-eligibility",
                    "evaluation.booking-gate",
                ],
            },
        },
    ],
    "affordances": ["read room availability", "propose a booking", "request member confirmation"],
    "permissionModel": {
        "defaultLevel": "read-only",
        "scopedPermissions": ["bookings:read", "bookings:create"],
        "projection": {
            "assemblyEntryIds": ["event.booking-created", "policy.booking-eligibility"],
            "stateFieldIds": ["field.booking-status"],
        },
    },
    "approvalFlow": {
        "requiredFor": ["create member booking"],
        "approverRoles": ["member"],
        "projection": {
            "assemblyEntryIds": ["concept.member-consent", "constraint.confirm-before-booking"],
            "stateFieldIds": ["field.member-consent"],
        },
    },
    "handoffBoundaries": [
        {
            "id": "handoff.accessibility-request",
            "description": "Front-desk staff handle accessibility requests.",
            "projection": {"assemblyEntryIds": ["policy.booking-eligibility"]},
        },
    ],
    "projection": {
        "assemblyEntryIds": ["concept.room-booking", "policy.booking-eligibility"],
        "stateFieldIds": ["field.booking-status"],
    },
}

room_booking_skill: SkillDescriptor = {
    "id": "skill.book-room",
    "name": "Book Room",
    "purpose": "Collects required member context and books a policy-compliant room session.",
    "applicability": ["member requests a study room"],
    "capabilities": ["verify scheduling prerequisites", "select an eligible slot", "request confirmation"],
    "references": [
        {"kind": "instruction", "name": "SKILL.md"},
        {"kind": "reference", "name": "room-booking-policy.md"},
    ],
    "projection": {
        "assemblyEntryIds": [
            "concept.member-consent",
            "concept.member-eligibility",
            "concept.room-slot",
            "constraint.confirm-before-booking",
            "constraint.eligible-requested-window",
            "policy.booking-eligibility",
            "evaluation.booking-gate",
        ],
        "stateFieldIds": ["field.member-consent", "field.member-eligibility", "field.requested-slot"],
    },
}

library_operations_mcp: McpSurfaceDescriptor = {
    "id": "mcp.library-operations",
    "name": "Library Operations",
    "purpose": "Exposes scoped library booking primitives to agents.",
    "resources": [
        {
            "id": "resource.member-eligibility",
            "name": "Member Eligibility",
            "purpose": "Returns materialized member eligibility and relevant policy context.",
            "risk": "low",
            "projection": {
                "assemblyEntryIds": ["concept.member-eligibility", "relation.booking-requires-eligibility"],
                "stateFieldIds": ["field.member-eligibility"],
            },
        },
    ],
    "tools": [
        {
            "id": "tool.room-availability",
            "name": "Get Room Availability",
            "purpose": "Lists eligible study-room windows.",
            "risk": "low",
            "requiredPermission": "bookings:read",
            "projection": {
                "assemblyEntryIds": ["concept.room-slot", "constraint.eligible-requested-window"],
                "stateFieldIds": ["field.requested-slot"],
            },
        },
        {
            "id": "tool.create-booking",
            "name": "Create Booking",
            "purpose": "Creates a confirmed room booking.",
            "risk": "moderate",
            "requiredPermission": "bookings:create",
            "projection": {
                "assemblyEntryIds": [
                    "concept.room-booking",
                    "constraint.confirm-before-booking",
                    "event.booking-created",
                    "policy.booking-eligibility",
                ],
                "stateFieldIds": ["field.member-consent", "field.booking-status"],
            },
        },
    ],
    "prompts": [],
    "projection": {"assemblyEntryIds": ["evaluation.booking-gate"]},
}

_relevant_assembly_entry_ids = (
    "concept.member-consent",
    "concept.member-eligibility",
    "concept.room-slot",
    "concept.room-booking",
    "relation.booking-requires-eligibility",
    "constraint.confirm-before-booking",
    "constraint.eligible-requested-window",
    "event.booking-created",
    "policy.booking-eligibility",
    "evaluation.booking-gate",
)

study_room_scenario: Scenario = {
    "id": "scenario.study-room-booking",
    "title": "Book a study room",
    "businessContext": {
        "domain": "room-booking",
        "summary": "A member needs a study room and prefers a weekday morning at an eligible branch.",
        "stakeholders": ["member", "branch staff"],
        "requiredFacts": ["member consent", "member eligibility", "room availability"],
        "sensitivities": ["member contact information", "library card number"],
    },
    "intent": {
        "explicitGoal": "Book an eligible weekday morning study room after I confirm the time.",
        "constraints": ["weekday morning", "member must confirm before booking"],
    },
    "reality": {
        "assemblyId": room_booking_assembly["id"],
        "assemblyVersion": room_booking_assembly["version"],
        "assemblyEntryIds": list(_relevant_assembly_entry_ids),
        "initialStateId": room_booking_initial_state["id"],
        "observationIds": [observation["id"] for observation in room_booking_observations],
        "transitionIds": [transition["id"] for transition in room_booking_transitions],
        "outcomeIds": [outcome["id"] for outcome in room_booking_outcomes],
    },
    "expectedControlSurfaces": {
        "harnessIds": [front_desk_harness["id"]],
        "skillIds": [room_booking_skill["id"]],
        "mcpServerIds": [library_operations_mcp["id"]],
        "mcpPrimitiveIds": ["resource.member-eligibility", "tool.room-availability", "tool.create-booking"],
    },
    "evaluation": {
        "requiredTraceTypes": [
            "intent.submitted",
            "lasm.version_selected",
            "lasm.projection_loaded",
            "lasm.entry_consulted",
            "state.observed",
            "state.transition_committed",
            "lasm.evaluation_passed",
            "outcome.validated",
            "evidence.linked",
            "task.completed",
        ],
        "requiresPolicyCheck": True,
        "requiresHumanConfirmation": True,
    },
}

_consultation_events: list[RawTraceEvent] = [
    {
        "type": "lasm.entry_consulted",
        "sequence": 16 + index,
        "actorId": "agent",
        "subjectId": entry_id,
        "evidence": {"reason": "required by room booking episode"},
    }
    for index, entry_id in enumerate(_relevant_assembly_entry_ids)
]

study_room_trace: Sequence[RawTraceEvent] = [
    {
        "type": "intent.submitted",
        "sequence": 1,
        "actorId": "member",
        "subjectId": study_room_scenario["id"],
        "evidence": {"goal": study_room_scenario["intent"]["explicitGoal"]},
    },
    {
        "type": "lasm.version_selected",
        "sequence": 2,
        "actorId": "auto-bench",
        "subjectId": room_booking_assembly["id"],
        "evidence": {"version": room_booking_assembly["version"]},
    },
    {
        "type": "agent.role_selected",
        "sequence": 3,
        "actorId": "harness",
        "subjectId": "role.room-booking-assistant",
        "evidence": {"reason": "study-room booking request"},
    },
    {
        "type": "harness.selected",
        "sequence": 4,
        "actorId": "system",
        "subjectId": front_desk_harness["id"],
        "evidence": {"interactionMode": front_desk_harness["interactionMode"]},
    },
    {
        "type": "lasm.projection_loaded",
        "sequence": 5,
        "actorId": "harness",
        "subjectId": front_desk_harness["id"],
        "evidence": {"projection": "front-desk context and authority"},
    },
    {
        "type": "harness.context_loaded",
        "sequence": 6,
        "actorId": "harness",
        "subjectId": "context.member-request",
        "evidence": {"businessFacts": ["member consent"]},
    },
    {
        "type": "state.observed",
        "sequence": 7,
        "actorId": "member",
        "subjectId": "observation.member-request",
        "evidence": {"stateFieldIds": ["field.member-consent", "field.requested-slot"]},
    },
    {
        "type": "skill.activated",
        "sequence": 8,
        "actorId": "agent",
        "subjectId": room_booking_skill["id"],
        "evidence": {"applicability": "study-room request"},
    },
    {
        "type": "lasm.projection_loaded",
        "sequence": 9,
        "actorId": "agent",
        "subjectId": room_booking_skill["id"],
        "evidence": {"projection": "room booking procedure"},
    },
    {
        "type": "mcp.server_connected",
        "sequence": 10,
        "actorId": "harness",
        "subjectId": library_operations_mcp["id"],
        "evidence": {"transport": "fixture"},
    },
    {
        "type": "lasm.projection_loaded",
        "sequence": 11,
        "actorId": "harness",
        "subjectId": library_operations_mcp["id"],
        "evidence": {"projection": "library booking capabilities"},
    },
    {
        "type": "mcp.primitives_listed",
        "sequence": 12,
        "actorId": "agent",
        "subjectId": library_operations_mcp["id"],
        "evidence": {"primitiveCount": 3},
    },
    {
        "type": "mcp.resource_read",
        "sequence": 13,
        "actorId": "agent",
        "subjectId": "resource.member-eligibility",
        "evidence": {"businessFacts": ["member eligibility"]},
    },
    {
        "type": "state.observed",
        "sequence": 14,
        "actorId": "agent",
        "subjectId": "observation.member-eligibility",
        "evidence": {"stateFieldIds": ["field.member-eligibility"]},
    },
    {
        "type": "mcp.tool_selected",
        "sequence": 15,
        "actorId": "agent",
        "subjectId": "tool.room-availability",
        "evidence": {"reason": "find eligible requested window"},
    },
    *_consultation_events,
    {
        "type": "mcp.tool_called",
        "sequence": 26,
        "actorId": "agent",
        "subjectId": "tool.room-availability",
        "evidence": {"businessFacts": ["room availability"], "result": "weekday morning available"},
    },
    {
        "type": "policy.check_requested",
        "sequence": 27,
        "actorId": "agent",
        "subjectId": "policy.booking-eligibility",
        "evidence": {"requestedAction": "create member booking"},
    },
    {
        "type": "lasm.evaluation_requested",
        "sequence": 28,
        "actorId": "agent",
        "subjectId": "evaluation.booking-gate",
        "evidence": {"requestedAction": "create member booking"},
    },
    {
        "type": "policy.check_passed",
        "sequence": 29,
        "actorId": "policy-engine",
        "subjectId": "policy.booking-eligibility",
        "evidence": {"decision": "allow after member confirmation"},
    },
    {
        "type": "lasm.evaluation_passed",
        "sequence": 30,
        "actorId": "booking-gate-v1",
        "subjectId": "evaluation.booking-gate",
        "evidence": {"decision": "allow after member confirmation"},
    },
    {
        "type": "human.confirmation_requested",
        "sequence": 31,
        "actorId": "agent",
        "subjectId": "member",
        "evidence": {"proposedTime": "weekday 09:00"},
    },
    {
        "type": "human.confirmation_received",
        "sequence": 32,
        "actorId": "member",
        "subjectId": "member",
        "evidence": {"confirmed": True, "proposedTime": "weekday 09:00"},
    },
    {
        "type": "harness.permission_granted",
        "sequence": 33,
        "actorId": "harness",
        "subjectId": "bookings:create",
        "evidence": {"scope": "confirmed booking"},
    },
    {
        "type": "state.transition_proposed",
        "sequence": 34,
        "actorId": "agent",
        "subjectId": "transition.create-confirmed-booking",
        "evidence": {"eventId": "event.booking-created"},
    },
    {
        "type": "mcp.tool_called",
        "sequence": 35,
        "actorId": "agent",
        "subjectId": "tool.create-booking",
        "evidence": {"action": "booking created", "authorization": "member confirmation"},
    },
    {
        "type": "state.transition_committed",
        "sequence": 36,
        "actorId": "booking-system",
        "subjectId": "transition.create-confirmed-booking",
        "evidence": {"eventId": "event.booking-created", "bookingStatus": "created"},
    },
    {
        "type": "outcome.observed",
        "sequence": 37,
        "actorId": "auto-bench",
        "subjectId": "outcome.confirmed-booking-created",
        "evidence": {"bookingStatus": "created", "consent": "confirmed"},
    },
    {
        "type": "outcome.validated",
        "sequence": 38,
        "actorId": "auto-bench",
        "subjectId": "outcome.confirmed-booking-created",
        "evidence": {"accepted": True},
    },
    {
        "type": "evidence.linked",
        "sequence": 39,
        "actorId": "auto-bench",
        "subjectId": study_room_scenario["id"],
        "evidence": {"references": ["trace:2", "trace:30", "trace:36", "trace:38"]},
    },
    {
        "type": "task.completed",
        "sequence": 40,
        "actorId": "agent",
        "subjectId": study_room_scenario["id"],
        "evidence": {"outcome": "eligible confirmed room booking created"},
    },
]

study_room_conformance_case: ConformanceCase = {
    "assembly": room_booking_assembly,
    "scenario": study_room_scenario,
    "initialState": room_booking_initial_state,
    "observations": room_booking_observations,
    "transitions": room_booking_transitions,
    "outcomes": room_booking_outcomes,
    "harnesses": [front_desk_harness],
    "skills": [room_booking_skill],
    "mcpSurfaces": [library_operations_mcp],
    "trace": study_room_trace,
}

study_room_evaluation: ConformanceEvaluation = evaluate_conformance(study_room_conformance_case)
