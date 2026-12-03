"""The ``lasm-conformance-fixtures`` file schema, defined once as JSON Schema Draft 2020-12 data.

Rendered to ``lasm_core/schemas/fixtures/`` by ``scripts/write_schemas.py`` and checked by
``lasm_core.conformance_fixtures`` against the same definitions. The schema describes shape;
suite vocabularies, step references and bindings are checked by ``validate_fixture_file``.
"""

from __future__ import annotations

from ._json_schema import JsonSchema
from ._schema_v1 import DEFINITIONS, DRAFT, STRING, STRINGS, _array, _enum, _record, _ref

FIXTURE_FORMAT = "lasm-conformance-fixtures"
FIXTURE_FORMAT_VERSION = 1
SUITES = ("governance-decision", "governance-ledger", "ledger-storage", "episode")
OUTCOMES = ("ok", "conflict", "invalid", "unauthorized", "idempotency-mismatch", "fail-closed", "unavailable", "unsupported")
BODY_MATCHES = ("exact", "subset")
INVARIANTS = ("per-stream-gapless", "no-global-skip", "global-complete", "idempotent-retry")
APPLICATION_STATES = ("active", "suspended", "retired")
SUBJECT_STATES = ("ready", "not-ready")
DEVIATION_SCOPES = ("value", "case")

JSON_OBJECT: JsonSchema = {"type": "object", "additionalProperties": _ref("JsonValue")}
COUNT: JsonSchema = {"type": "integer", "minimum": 1}
INDEX: JsonSchema = {"type": "integer", "minimum": 0}

FIXTURE_DEFINITIONS: dict[str, JsonSchema] = {
    "JsonNumber": DEFINITIONS["JsonNumber"],
    "JsonValue": DEFINITIONS["JsonValue"],
    "SafeInteger": DEFINITIONS["SafeInteger"],
    "FixtureSource": {
        "type": "object",
        "properties": {"project": STRING},
        "required": ["project"],
        "additionalProperties": STRING,
    },
    "RecordedEvent": _record({
        "streamId": STRING,
        "streamVersion": _ref("SafeInteger"),
        "type": STRING,
        "schemaVersion": _ref("SafeInteger"),
        "data": _ref("JsonValue"),
    }),
    "GivenApplication": _record({"application_id": STRING, "state": _enum(*APPLICATION_STATES)}),
    "Given": _record(
        {},
        {"events": _array(_ref("RecordedEvent")), "applications": _array(_ref("GivenApplication")), "subjectState": _enum(*SUBJECT_STATES)},
    ),
    "Expectation": _record(
        {"outcome": _enum(*OUTCOMES)},
        {"body": _ref("JsonValue"), "sameAs": INDEX, "bodyMatch": _enum(*BODY_MATCHES)},
    ),
    # A step sends either ``input`` or ``rawBody`` (sent as is, for malformed-request cases). ``credential``
    # names a principal the run supplies; "none" sends no credential and "wrong" one the subject never issued.
    "Step": _record({"call": STRING, "expect": _ref("Expectation")}, {"input": JSON_OBJECT, "rawBody": STRING, "credential": STRING}),
    "ScheduleWriter": _record(
        {"stream": STRING, "eventType": STRING, "batches": COUNT},
        {"batchSize": COUNT, "principal": STRING, "retryEvery": COUNT},
    ),
    "Schedule": _record(
        {"writers": _array(_ref("ScheduleWriter")), "seeds": _array(_ref("SafeInteger")), "invariants": _array(_enum(*INVARIANTS))},
        {"maxDelayMs": INDEX, "pollLimit": COUNT},
    ),
    "Case": _record(
        {"id": STRING, "description": STRING},
        {"tags": STRINGS, "given": _ref("Given"), "steps": _array(_ref("Step")), "schedule": _ref("Schedule")},
    ),
    # A value deviation replaces the expected value at ``path`` for one subject. A case deviation says the
    # case does not apply to that subject at all; it has no path or observed value.
    "Deviation": _record(
        {"subject": STRING, "case": STRING, "reason": STRING},
        {"scope": _enum(*DEVIATION_SCOPES), "path": STRING, "observed": _ref("JsonValue"), "step": INDEX, "change": STRING},
    ),
    "FixtureFile": _record(
        {
            "format": {"const": FIXTURE_FORMAT},
            "formatVersion": {"const": FIXTURE_FORMAT_VERSION},
            "suite": _enum(*SUITES),
            "source": _ref("FixtureSource"),
            "cases": _array(_ref("Case")),
        },
        {"draftNotes": STRINGS, "deviations": _array(_ref("Deviation"))},
    ),
}


def fixture_schema_id() -> str:
    return f"urn:lasm-core:fixtures:{FIXTURE_FORMAT}:v{FIXTURE_FORMAT_VERSION}"


def fixture_schema() -> JsonSchema:
    return {
        "$schema": DRAFT,
        "$id": fixture_schema_id(),
        "title": f"Lasm conformance fixture file, version {FIXTURE_FORMAT_VERSION}",
        "$defs": dict(sorted(FIXTURE_DEFINITIONS.items())),
        **_ref("FixtureFile"),
    }


def schema_files() -> dict[str, JsonSchema]:
    """The checked-in fixture schema files, keyed by file name."""
    return {f"{FIXTURE_FORMAT}.v{FIXTURE_FORMAT_VERSION}.schema.json": fixture_schema()}
