"""The in-process governance subject behind real HTTP, with the hosted actor's routes.

Each ``/i/<instance id>`` is its own fresh ``InProcessGovernance``; ids starting with
``not-ready-`` are instances that never became ready. Like Cloudflare's bot check, it refuses
Python's default user agent.
"""

from __future__ import annotations

import json
import threading
import urllib.parse
from collections.abc import Iterator
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from lasm_core.conformance_fixtures import FixtureCall
from lasm_core.conformance_subjects import InProcessGovernance

CREDENTIALS = {"decide": "g-decide", "policy": "g-policy", "read": "g-read", "management": "g-manage"}
_PRINCIPALS = {bearer: name for name, bearer in CREDENTIALS.items()}
_ROUTES = {("POST", "decisions"): "decide", ("POST", "policy/accept"): "accept-policy", ("PUT", "manage/applications"): "put-application", ("GET", "recorded"): "read-stream"}
_STATUS = {"ok": 200, "invalid": 400, "unauthorized": 401, "conflict": 409, "unavailable": 503, "unsupported": 404}


@contextmanager
def serve() -> Iterator[str]:
    instances: dict[str, InProcessGovernance] = {}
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

        def _handle(self, method: str) -> None:
            if self.headers.get("User-Agent", "").startswith("Python-urllib"):
                return self._send(403, {"error": "1010"})
            parts = urllib.parse.urlsplit(self.path).path.split("/")
            if len(parts) < 4 or parts[1] != "i":
                return self._send(404)
            instance_id, rest = parts[2], parts[3:]
            route = (method, "/".join(rest[:2]) if rest[0] in ("policy", "manage") else rest[0])
            call_name = _ROUTES.get(route)
            if call_name is None:
                return self._send(404)
            with lock:
                subject = instances.setdefault(instance_id, InProcessGovernance({"subjectState": "not-ready"} if instance_id.startswith("not-ready-") else {}))
            header = self.headers.get("Authorization", "")
            principal = _PRINCIPALS.get(header.removeprefix("Bearer ")) if header.startswith("Bearer ") else None
            call: FixtureCall = {"step": 0, "call": call_name, "credential": principal or "none"}
            if call_name == "read-stream":
                call["input"] = {"stream_id": urllib.parse.unquote(rest[1])}
            else:
                call["rawBody"] = self.rfile.read(int(self.headers.get("Content-Length", 0))).decode()
            with lock:
                observed = subject(call)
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
