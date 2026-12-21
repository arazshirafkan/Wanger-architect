import logging
import re

from fastapi.testclient import TestClient

from wanger_architect.main import app


def test_request_id_is_generated_returned_and_logged(caplog) -> None:
    with caplog.at_level(logging.INFO, logger="wanger_architect.request"):
        with TestClient(app) as client:
            response = client.get("/api/v1/health")

    request_id = response.headers["X-Request-ID"]
    assert re.fullmatch(r"[a-f0-9]{32}", request_id)
    assert request_id in caplog.text
    assert "path=/api/v1/health" in caplog.text


def test_safe_client_request_id_is_preserved() -> None:
    with TestClient(app) as client:
        response = client.get(
            "/api/v1/health",
            headers={"X-Request-ID": "staging-check-123"},
        )

    assert response.headers["X-Request-ID"] == "staging-check-123"


def test_invalid_client_request_id_is_replaced() -> None:
    with TestClient(app) as client:
        response = client.get(
            "/api/v1/health",
            headers={"X-Request-ID": "not a safe request id"},
        )

    assert response.headers["X-Request-ID"] != "not a safe request id"
    assert re.fullmatch(r"[a-f0-9]{32}", response.headers["X-Request-ID"])
