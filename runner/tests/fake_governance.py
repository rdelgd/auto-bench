"""The in-process governance subject behind real HTTP, with the hosted actor's routes and management.

Each ``/i/<instance id>`` is its own fresh ``InProcessGovernance``. As on the actor (nuveris
message 024): ``PUT manage/config`` and ``PUT manage/grants/<id>`` take the management bearer;
a call's bearer must hash to a grant for that call's operation; and an instance is ready once it
is configured and every policy stream its config names has an accepted policy. Like Cloudflare's
bot check, it refuses Python's default user agent.
"""

from __future__ import annotations

import hashlib
import json
import threading
import urllib.parse
from collections.abc import Iterator
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from lasm_core.conformance_fixtures import FixtureCall
from lasm_core.conformance_subjects import InProcessGovernance

MANAGEMENT = "g-manage"
_ROUTES = {("POST", "decisions"): "decide", ("POST", "policy/accept"): "accept-policy", ("PUT", "manage/applications"): "put-application", ("GET", "recorded"): "read-stream"}
_OPERATIONS = {"decide": "governance.decide", "accept-policy": "governance.policy.accept", "read-stream": "governance.read"}
_STATUS = {"ok": 200, "invalid": 400, "unauthorized": 401, "conflict": 409, "unavailable": 503, "unsupported": 404}


class Instance:
    def __init__(self) -> None:
        self.subject = InProcessGovernance({})
        self.config: dict[str, Any] | None = None
        self.grants: dict[str, str] = {}  # credential sha256 -> operation

    def ready(self) -> bool:
        if self.config is None:
            return False
        accepted = {event["streamId"] for event in self.subject.events}
        return all(stream in accepted for stream in self.config["policy_streams"])


@contextmanager
def serve() -> Iterator[str]:
    instances: dict[str, Instance] = {}
    lock = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args: Any) -> None:
            pass

        def _send(self, status: int, body: object = None) -> None:
            payload = b"" if body is None else json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def _bearer(self) -> str | None:
            header = self.headers.get("Authorization", "")
            return header.removeprefix("Bearer ") if header.startswith("Bearer ") else None

        def _handle(self, method: str) -> None:
            if self.headers.get("User-Agent", "").startswith("Python-urllib"):
                return self._send(403, {"error": "1010"})
            parts = urllib.parse.urlsplit(self.path).path.split("/")
            if len(parts) < 4 or parts[1] != "i":
                return self._send(404)
            with lock:
                instance = instances.setdefault(parts[2], Instance())
            rest = parts[3:]
            body = self.rfile.read(int(self.headers.get("Content-Length", 0))).decode() if method != "GET" else ""
            if method == "PUT" and rest[:2] in (["manage", "config"], ["manage", "grants"]):
                if self._bearer() != MANAGEMENT:
                    return self._send(401)
                data = json.loads(body)
                with lock:
                    if rest[1] == "config":
                        instance.config = data
                    else:
                        instance.grants[data["credential_sha256"]] = data["operation"]
                return self._send(200, {"acknowledged": data["revision"]})
            route = (method, "/".join(rest[:2]) if rest[0] in ("policy", "manage") else rest[0])
            call_name = _ROUTES.get(route)
            if call_name is None:
                return self._send(404)
            bearer = self._bearer()
            if call_name == "put-application":
                authorized = bearer == MANAGEMENT
            else:
                authorized = bearer is not None and instance.grants.get(hashlib.sha256(bearer.encode()).hexdigest()) == _OPERATIONS[call_name]
            call: FixtureCall = {"step": 0, "call": call_name, "credential": "granted" if authorized else "none"}
            if call_name == "read-stream":
                call["input"] = {"stream_id": urllib.parse.unquote(rest[1])}
            else:
                call["rawBody"] = body
            with lock:
                # Management keeps working while not ready, so a seeded instance can be held back.
                instance.subject.ready = instance.ready() or call_name in ("accept-policy", "put-application")
                observed = instance.subject(call)
            status = 422 if call_name == "accept-policy" and observed["outcome"] == "invalid" and "body" in observed else _STATUS[observed["outcome"]]
            self._send(status, observed.get("body"))

        def do_GET(self) -> None:
            self._handle("GET")

        def do_POST(self) -> None:
            self._handle("POST")

        def do_PUT(self) -> None:
            self._handle("PUT")

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}"
    finally:
        server.shutdown()
        server.server_close()
