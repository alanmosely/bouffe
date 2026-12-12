"""Local agent transport. Only send credentials to the configured server."""

import json
import os
import urllib.request
import urllib.error
from urllib.parse import urlparse


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def request(path, scope, body=None, key=None):
    url = os.getenv("BOUFFE_URL", "").rstrip("/")
    parsed = urlparse(url)
    local = parsed.hostname in ("127.0.0.1", "localhost", "::1")
    if (
        not parsed.hostname
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
        or (parsed.scheme != "https" and not (parsed.scheme == "http" and local))
    ):
        raise ValueError(
            "Use the private HTTPS address for BOUFFE_URL or an HTTP loopback address."
        )
    token = os.getenv("BOUFFE_" + scope + "_TOKEN", "")
    if not token and not local:
        raise ValueError(
            "Configure BOUFFE_" + scope + "_TOKEN in the client environment."
        )
    headers = {"Accept": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    if key:
        headers["Idempotency-Key"] = key
    if body is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url + path, data=body, headers=headers)
    try:
        with urllib.request.build_opener(NoRedirect()).open(
            req, timeout=15
        ) as response:
            return json.load(response)
    except urllib.error.HTTPError as e:
        try:
            message = json.load(e).get("detail", "")
        except (ValueError, AttributeError):
            message = ""
        raise ValueError(
            f"Bouffe returned HTTP {e.code}. {str(message)[:400]}"
        ) from None
    except (urllib.error.URLError, TimeoutError):
        raise ValueError(
            "Cannot reach Bouffe. Check the private network and server address."
        ) from None
