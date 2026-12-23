#!/usr/bin/env python3
"""Low-volume HTTPS liveness/readiness probe for the isolated staging site."""

from __future__ import annotations

import json
import os
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


def validate_base_url(value: str) -> str:
    parsed = urlsplit(value)
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or "staging" not in parsed.hostname.lower()
        or parsed.username
        or parsed.password
        or parsed.path not in {"", "/"}
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError(
            "STAGING_BASE_URL must be an HTTPS origin whose hostname contains 'staging'"
        )
    return f"https://{parsed.netloc}"


def probe(url: str, timeout: float = 10.0) -> dict[str, object]:
    request = Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "Wanger-Staging-Monitor/1.0",
        },
    )
    started = time.monotonic()
    try:
        with urlopen(request, timeout=timeout) as response:
            status = response.status
            request_id = response.headers.get("X-Request-ID")
    except HTTPError as error:
        status = error.code
        request_id = error.headers.get("X-Request-ID")
    except (URLError, TimeoutError, OSError) as error:
        return {
            "url": url,
            "ok": False,
            "error": type(error).__name__,
            "duration_ms": round((time.monotonic() - started) * 1000),
        }
    return {
        "url": url,
        "ok": status == 200,
        "status": status,
        "request_id": request_id,
        "duration_ms": round((time.monotonic() - started) * 1000),
    }


def send_alert(webhook: str, failures: list[dict[str, object]]) -> bool:
    parsed = urlsplit(webhook)
    if parsed.scheme != "https" or not parsed.hostname:
        print("Alert webhook ignored: it must use HTTPS.", file=sys.stderr)
        return False
    alert_text = "Wanger Architect staging check failed: " + json.dumps(failures)
    payload = json.dumps({"text": alert_text}).encode()
    request = Request(
        webhook,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "Wanger-Staging-Monitor/1.0",
        },
        method="POST",
    )
    try:
        with urlopen(request, timeout=10) as response:
            return 200 <= int(response.status) < 300
    except (HTTPError, URLError, TimeoutError, OSError):
        print("Alert delivery failed; inspect the GitHub Actions run.", file=sys.stderr)
        return False


def main() -> int:
    raw_url = os.environ.get("STAGING_BASE_URL", "")
    try:
        base_url = validate_base_url(raw_url)
    except ValueError as error:
        print(str(error), file=sys.stderr)
        return 2

    results = [
        probe(base_url + "/api/v1/health"),
        probe(base_url + "/api/v1/ready"),
    ]
    print(json.dumps(results, indent=2))
    failures = [result for result in results if not result["ok"]]
    if failures:
        webhook = os.environ.get("OPERATIONS_ALERT_WEBHOOK_URL", "")
        if webhook:
            send_alert(webhook, failures)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
