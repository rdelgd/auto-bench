"""An in-memory rastro behind real HTTP, following ``reconstitution-rastro-http-surface.md``.

It exists to test the adapter and the suite, not to stand in for rastro. As under D-020, an unknown
route gets the entry point's bare ``401``; there is no ``404``. ``faulty=True`` makes
every third global position visible only after a delay, so readers can see a later position
before an earlier one: the deliberately faulty reference the suite must fail against.
"""

from __future__ import annotations

import json
import threading
import time
import urllib.parse
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

KINDS = ("test", "policy", "conformance", "application", "episode")
RESERVED = ("evidence/", "sampled-out/")


@dataclass
class Grant:
    principal: str
    appends: set[tuple[str, str]] = field(default_factory=set)
    reads: bool = False


GRANTS = {
    "t-default": Grant("default-app", {("test", "probe.appended")}),
    "t-writer-b": Grant("writer-b-app", {("test", "probe.appended")}),
    "t-witness": Grant("witness-app", {("test", "probe.appended")}),
    "t-reader": Grant("reader-app", reads=True),
    "t-conformance": Grant("auto-bench-conformance", {("conformance", "conformance.observed"), ("conformance", "conformance.judged")}),
    # For seeding a Pinekin episode as the real writers would record it.
    "t-lasm-pinekin": Grant("lasm-pinekin", {("policy", "policy.accepted"), ("application", "decision.made")}),
    "t-pinekin-game": Grant("pinekin-game-0001", {("episode", "pinekin.episode.seeded"), ("episode", "pinekin.permit.confirmed")}),
    # A misconfigured grant: the game allowed to write decisions, which only governance should.
    "t-game-writes-decisions": Grant("pinekin-game-0001", {("application", "decision.made")}),
}
CREDENTIALS = {"default": "t-default", "writer-b": "t-writer-b", "witness": "t-witness", "reader": "t-reader"}
PUBLISH_CREDENTIALS = {"conformance": "t-conformance", "reader": "t-reader"}


class Ledger:
    def __init__(self, faulty: bool) -> None:
        self.faulty = faulty
        self.lock = threading.Lock()
        self.streams: dict[str, list[dict[str, Any]]] = {}
        self.next_position = 1
        self.visible: dict[int, dict[str, Any]] = {}

    def _publish(self, position: int, event: dict[str, Any]) -> None:
        with self.lock:
            self.visible[position] = event
            event["global_position"] = position

    def append(self, grant: Grant, stream_id: str, body: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        kind, _, _ = stream_id.partition(":")
        if kind not in KINDS or set(body) - {"expected_version", "events"} or "expected_version" not in body:
            return 400, {"error": "invalid_request", "message": "Bad request."}
        events = body["events"]
        if any(event["event_id"].startswith(RESERVED) for event in events):
            return 400, {"error": "invalid_request", "message": "Reserved event id."}
        if any((kind, event["type"]) not in grant.appends for event in events):
            return 403, {"error": "forbidden", "message": "Not granted."}
        delayed: list[tuple[int, dict[str, Any]]] = []
        with self.lock:
            stream = self.streams.setdefault(stream_id, [])
            recorded = {event["event_id"]: event for event in stream}
            existing = [recorded[event["event_id"]] for event in events if event["event_id"] in recorded]
            same = [
                old["principal"] == grant.principal and all(old[key] == new.get(key, {} if key == "metadata" else None) for key in ("type", "schema_version", "data", "metadata"))
                for old, new in zip(existing, (event for event in events if event["event_id"] in recorded))
            ]
            if existing and not all(same):
                return 422, {"error": "idempotency_mismatch", "message": "Recorded with other contents or principal."}
            if existing and len(existing) < len(events):
                return 422, {"error": "partial_replay", "message": "The batch partly overlaps."}
            if existing:
                versions = [old["stream_version"] for old in existing]
                return 200, {"first_version": min(versions), "last_version": max(versions), "replayed": True}
            if body["expected_version"] != len(stream):
                return 409, {"error": "version_conflict", "message": "Stale.", "detail": {"expected_version": body["expected_version"], "actual_version": len(stream)}}
            first = len(stream) + 1
            for offset, event in enumerate(events):
                stored = {**event, "metadata": event.get("metadata", {}), "stream_id": stream_id, "stream_version": first + offset, "principal": grant.principal, "recorded_at": int(time.time() * 1e6)}
                stream.append(stored)
                position, self.next_position = self.next_position, self.next_position + 1
                if self.faulty and position % 3 == 1:
                    delayed.append((position, stored))
                else:
                    self.visible[position] = stored
                    stored["global_position"] = position
        for position, stored in delayed:
            threading.Timer(0.3, self._publish, (position, stored)).start()
        return 200, {"first_version": first, "last_version": first + len(events) - 1, "replayed": False}

    def read_stream(self, stream_id: str, from_version: int, limit: int) -> list[dict[str, Any]]:
        with self.lock:
            return [dict(e) for e in self.streams.get(stream_id, []) if e["stream_version"] >= from_version][:limit]

    def read_global(self, from_position: int, limit: int) -> list[dict[str, Any]]:
        with self.lock:
            return [dict(self.visible[p]) for p in sorted(self.visible) if p >= from_position][:limit]


def _handler(ledger: Ledger) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args: Any) -> None:
            pass

        def _send(self, status: int, body: dict[str, Any]) -> None:
            payload = json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def _unknown_route(self) -> None:
            self._send(401, {"error": "unauthenticated"})

        def _grant(self) -> Grant | None:
            header = self.headers.get("Authorization", "")
            return GRANTS.get(header.removeprefix("Bearer ")) if header.startswith("Bearer ") else None

        def _route(self) -> tuple[str | None, dict[str, str]]:
            url = urllib.parse.urlsplit(self.path)
            query = dict(urllib.parse.parse_qsl(url.query))
            parts = url.path.split("/")
            if len(parts) == 5 and parts[1:3] == ["v1", "streams"] and parts[4] == "events":
                return urllib.parse.unquote(parts[3]), query
            return ("" if url.path == "/v1/events" else None), query

        def do_POST(self) -> None:
            stream_id, _ = self._route()
            grant = self._grant()
            if not stream_id:
                return self._unknown_route()
            if grant is None:
                return self._send(401, {"error": "unauthenticated", "message": "No credential."})
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            self._send(*ledger.append(grant, stream_id, body))

        def do_GET(self) -> None:
            stream_id, query = self._route()
            grant = self._grant()
            if stream_id is None:
                return self._unknown_route()
            if grant is None:
                return self._send(401, {"error": "unauthenticated", "message": "No credential."})
            if not grant.reads:
                return self._send(403, {"error": "forbidden", "message": "No read grant."})
            if stream_id:
                events = ledger.read_stream(stream_id, int(query.get("from_version", 1)), int(query.get("limit", 100)))
            else:
                events = ledger.read_global(int(query.get("from_position", 1)), int(query.get("limit", 100)))
            self._send(200, {"events": events})

        def _immutable(self) -> None:
            stream_id, _ = self._route()
            if not stream_id:
                return self._unknown_route()
            self._send(405, {"error": "method_not_allowed", "message": "Events are immutable."})

        do_PUT = do_PATCH = do_DELETE = _immutable

    return Handler


@contextmanager
def serve(faulty: bool = False) -> Iterator[str]:
    server = ThreadingHTTPServer(("127.0.0.1", 0), _handler(Ledger(faulty)))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}"
    finally:
        server.shutdown()
        server.server_close()
