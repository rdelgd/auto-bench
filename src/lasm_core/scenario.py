from __future__ import annotations

from collections.abc import Sequence
from typing import NotRequired, TypedDict

from .trace import AgenticEventType


class BusinessContext(TypedDict):
    domain: str
    summary: str
    stakeholders: Sequence[str]
    requiredFacts: Sequence[str]
    sensitivities: Sequence[str]


class UserIntent(TypedDict):
    explicitGoal: str
    constraints: Sequence[str]
    inferredGoals: NotRequired[Sequence[str]]


class ExpectedControlSurfaces(TypedDict):
    harnessIds: Sequence[str]
    skillIds: Sequence[str]
    mcpServerIds: Sequence[str]
    mcpPrimitiveIds: Sequence[str]
    weightPatchIds: NotRequired[Sequence[str]]


class RealityReferenceSet(TypedDict):
    assemblyId: str
    assemblyVersion: str
    assemblyEntryIds: Sequence[str]
    initialStateId: str
    observationIds: Sequence[str]
    transitionIds: Sequence[str]
    outcomeIds: Sequence[str]


class EvaluationExpectations(TypedDict):
    requiredTraceTypes: Sequence[AgenticEventType]
    requiresPolicyCheck: bool
    requiresHumanConfirmation: bool


class Scenario(TypedDict):
    id: str
    title: str
    businessContext: BusinessContext
    intent: UserIntent
    reality: RealityReferenceSet
    expectedControlSurfaces: ExpectedControlSurfaces
    evaluation: EvaluationExpectations
