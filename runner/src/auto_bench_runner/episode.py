"""The ``episode`` adapter: one exported Pinekin episode, and the ledger it was recorded in.

The export is ``patchrig.episode-export/1`` (in-vitro-patching's witness intake, shared with
paseo-core's game backend). ``read-export`` serves it; ``redecide`` re-derives governance's
answers in process with ``lasm_core.decide_request`` from the export's own editions and request,
so recorded decisions can be checked against the policy they cite; ``read-event`` reads one
event from the ledger by stream and version, and ``read-decision`` finds a decision on a stream
by its D-016 event id, both under a ``ledger.read`` grant.

A stale proposal produces two decisions (paseo-core message 019): the first cites the original
proposal's edition and is stale; the game refreshes to the edition the stale check compared
with and asks again. The export's ``decision`` is that final one.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, cast

from lasm_core import EnvelopeEpisode, PolicyEditionProjection, decide_request, decision_event_id
from lasm_core.conformance_fixtures import CaseResult, FixtureCall, Observation, run_in_process

from .rastro import RastroLedger

_BINDING, _ACTION = "pinekin", "permit.issue"


def episode_envelope(path: Path) -> EnvelopeEpisode:
    export = json.loads(path.read_text(encoding="utf-8"))
    return {"episodeId": export["episodeId"], "exportDigest": "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()}


def _editions(export: Mapping[str, Any]) -> PolicyEditionProjection:
    policies: dict[str, dict[str, Any]] = {}
    for edition in export["editions"]:
        policy_id = f"{_BINDING}.{_ACTION}.{edition['jurisdiction']}"
        record = {key: edition[key] for key in ("edition", "validFrom", "supersedes", "authority", "terms", "text", "policy") if key in edition}
        policy = policies.setdefault(policy_id, {"policyId": policy_id, "binding": _BINDING, "action": _ACTION, "jurisdiction": edition["jurisdiction"], "editions": []})
        policy["editions"].append(record)
    return cast(PolicyEditionProjection, {"policies": [policies[key] for key in sorted(policies)], "findings": []})


def redecide(export: Mapping[str, Any], cite: str = "proposal") -> dict[str, Any]:
    """Governance's answer, in its wire form, recomputed from the export's editions and request.

    ``cite="proposal"`` cites the edition the original proposal used, as the first request did;
    ``cite="refreshed"`` cites the edition the stale check compared with, as the refreshed one did.
    """
    if cite not in ("proposal", "refreshed"):
        raise KeyError(f"cite {cite!r}")
    cited = export["proposal"]["policy"] if cite == "proposal" else export["staleCheck"]["comparedWith"]
    request, decision = export["request"], export["decision"]
    application_id = decision["record"]["streamId"].removeprefix("application:")
    event = decide_request(
        {"rules": [], "findings": []},
        _editions(export),
        [{"applicationId": application_id, "state": "active"}],
        {
            "decisionId": decision["decisionId"],
            "applicationId": application_id,
            "action": request["action"],
            "resource": {"jurisdiction": request["jurisdiction"], "world_tick": request["worldTick"], "facts": request["facts"]},
            "requestedBy": "game",
            "requestedAt": export.get("exportedAt", ""),
            "citedPolicy": cited,
        },
    )
    data = event["data"]
    answer: dict[str, Any] = {"decision": data["decision"], "basis": data["basis"]}
    if "reason" in data:
        answer["reason"] = data["reason"]
    if "policy" in data:
        answer["policy"] = {"stream_id": data["policy"]["streamId"], "stream_version": data["policy"]["streamVersion"]}
    if "stale" in data:
        answer["stale"] = data["stale"]
    return answer


class EpisodeSubject:
    """An exported episode and, for ``read-event``, the ledger it was recorded in (optional)."""

    def __init__(self, export: Mapping[str, Any], ledger: RastroLedger | None = None, credential: str = "reader") -> None:
        self.export = export
        self.ledger = ledger
        self.credential = credential

    def __call__(self, call: FixtureCall) -> Observation:
        name = call["call"]
        if name == "read-export":
            return {"outcome": "ok", "body": cast(Any, self.export)}
        if name == "redecide":
            try:
                return {"outcome": "ok", "body": redecide(self.export, cast(Mapping[str, Any], call.get("input", {})).get("cite", "proposal"))}
            except (KeyError, TypeError) as error:
                return {"outcome": "invalid", "body": {"missingFromExport": str(error)}}
        if name == "read-event":
            if self.ledger is None:
                return {"outcome": "unavailable", "body": {"reason": "no ledger configured"}}
            payload = cast(Mapping[str, Any], call.get("input", {}))
            read = self.ledger({"step": call["step"], "call": "read-stream", "input": {"stream_id": payload["stream_id"], "from_version": payload["stream_version"], "limit": 1}, "credential": self.credential})
            if read["outcome"] != "ok":
                return read
            events = cast(Sequence[Mapping[str, Any]], cast(Mapping[str, Any], read.get("body", {})).get("events", []))
            found = [event for event in events if event.get("stream_version") == payload["stream_version"]]
            return {"outcome": "ok", "body": cast(Any, found[0]) if found else None}
        if name == "read-decision":
            if self.ledger is None:
                return {"outcome": "unavailable", "body": {"reason": "no ledger configured"}}
            payload = cast(Mapping[str, Any], call.get("input", {}))
            wanted, version = decision_event_id(payload["decision_id"]), 1
            while True:
                read = self.ledger({"step": call["step"], "call": "read-stream", "input": {"stream_id": payload["stream_id"], "from_version": version, "limit": 1000}, "credential": self.credential})
                if read["outcome"] != "ok":
                    return read
                page = cast(Sequence[Mapping[str, Any]], cast(Mapping[str, Any], read.get("body", {})).get("events", []))
                match = next((event for event in page if event.get("event_id") == wanted), None)
                if match is not None or not page:
                    return {"outcome": "ok", "body": cast(Any, match)}
                version = page[-1]["stream_version"] + 1
        return {"outcome": "unsupported"}


def run_episode(
    document: Mapping[str, object],
    export: Mapping[str, Any],
    subject: str,
    ledger: RastroLedger | None = None,
    observations: list[Any] | None = None,
) -> list[CaseResult]:
    """Run an ``episode`` fixture file against one export, and the ledger when given.

    Without a ledger, ``read-event`` steps are unavailable, so their cases are cannot-tell.
    """
    episode = EpisodeSubject(export, ledger)

    def make(case: Mapping[str, object]) -> EpisodeSubject:
        return episode

    if observations is not None:
        from .record import recording

        return run_in_process(document, subject, recording(make, observations))
    return run_in_process(document, subject, make)
