from fastapi.testclient import TestClient

from wanger_architect import main
from wanger_architect.main import app


def test_liveness_endpoint() -> None:
    with TestClient(app) as client:
        response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_staging_liveness_sets_transport_security_headers(
    monkeypatch,
) -> None:
    monkeypatch.setattr(main.settings, "app_env", "staging")
    with TestClient(app) as client:
        response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.headers["strict-transport-security"] == (
        "max-age=31536000; includeSubDomains"
    )
    assert response.headers["x-content-type-options"] == "nosniff"
