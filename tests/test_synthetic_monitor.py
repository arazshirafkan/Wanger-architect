from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

import pytest

from wanger_architect.ops.synthetic_monitor import probe, validate_base_url


def test_monitor_requires_https_staging_origin() -> None:
    assert validate_base_url("https://wanger-architect-staging.pages.dev") == (
        "https://wanger-architect-staging.pages.dev"
    )
    for value in (
        "http://wanger-architect-staging.pages.dev",
        "https://wanger-architect.pages.dev",
        "https://user:pass@wanger-architect-staging.pages.dev",
        "https://wanger-architect-staging.pages.dev/path",
    ):
        with pytest.raises(ValueError):
            validate_base_url(value)


def test_probe_records_status_request_id_and_latency() -> None:
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            self.send_response(200)
            self.send_header("X-Request-ID", "synthetic-request-123")
            self.end_headers()
            self.wfile.write(b'{"status":"ok"}')

        def log_message(self, _format: str, *_args: object) -> None:
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        result = probe(f"http://127.0.0.1:{server.server_port}/api/v1/health")
    finally:
        server.shutdown()
        thread.join()
        server.server_close()
    assert result["ok"] is True
    assert result["status"] == 200
    assert result["request_id"] == "synthetic-request-123"
    assert isinstance(result["duration_ms"], int)
