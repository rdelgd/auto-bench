"""The one HTTP call both adapters make, with the standard library."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from collections.abc import Mapping

from lasm_core.conformance_fixtures import Observation, Outcome

# Cloudflare's bot check refuses Python's default user agent on workers.dev (error 1010).
USER_AGENT = "auto-bench-runner/0.1 (lasm conformance)"
# A bearer no subject ever issued, for the fixture credential "wrong".
WRONG_CREDENTIAL = "conformance-credential-never-issued"


def call(
    url: str,
    method: str,
    bearer: str | None,
    outcomes: Mapping[int, Outcome],
    body: object = None,
    raw_body: str | None = None,
    timeout: float = 10.0,
) -> Observation:
    """Send one request and classify the response with ``outcomes`` (status to outcome class).

    A connection failure is ``unavailable``. A status outside ``outcomes`` is a defect in the
    subject: it is reported as ``unavailable`` with the status, so it can never pass a case.
    """
    data = raw_body.encode("utf-8") if raw_body is not None else None if body is None else json.dumps(body).encode("utf-8")
    request = urllib.request.Request(url, data=data, method=method, headers={"User-Agent": USER_AGENT})
    if data is not None:
        request.add_header("Content-Type", "application/json")
    if bearer is not None:
        request.add_header("Authorization", f"Bearer {bearer}")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            status, payload = response.status, response.read()
    except urllib.error.HTTPError as error:
        status, payload = error.code, error.read()
    except (urllib.error.URLError, TimeoutError, ConnectionError):
        return {"outcome": "unavailable"}
    outcome = outcomes.get(status)
    if outcome is None:
        return {"outcome": "unavailable", "body": {"unexpectedStatus": status}}
    observation: Observation = {"outcome": outcome}
    if payload:
        try:
            observation["body"] = json.loads(payload)
        except ValueError:
            observation["body"] = {"unparseableBody": payload.decode("utf-8", "replace")}
    return observation
