from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from wanger_architect.main import app
from wanger_architect.users.dependencies import current_user


def authenticated_user():
    return SimpleNamespace(id=uuid4())


def test_calculation_api_requires_a_wanger_session() -> None:
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/calculations/area.rectangle",
            json={"inputs": {"width": 2, "height": 3}},
        )
    assert response.status_code == 401


def test_calculation_request_rejects_unknown_top_level_fields(
    monkeypatch,
) -> None:
    app.dependency_overrides[current_user] = authenticated_user
    monkeypatch.setattr(
        "wanger_architect.calculations.routes.consume_rate_limit",
        AsyncMock(return_value=True),
    )
    try:
        with TestClient(app) as client:
            response = client.post(
                "/api/v1/calculations/area.rectangle",
                json={"inputs": {"width": 2, "height": 3}, "debug": True},
            )
    finally:
        app.dependency_overrides.pop(current_user, None)
    assert response.status_code == 422


def test_invalid_calculation_values_return_422_not_internal_error(
    monkeypatch,
) -> None:
    app.dependency_overrides[current_user] = authenticated_user
    monkeypatch.setattr(
        "wanger_architect.calculations.routes.consume_rate_limit",
        AsyncMock(return_value=True),
    )
    try:
        with TestClient(app) as client:
            response = client.post(
                "/api/v1/calculations/area.rectangle",
                json={"inputs": {"width": [], "height": 3}},
            )
    finally:
        app.dependency_overrides.pop(current_user, None)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_calculation_input"


def test_calculation_api_enforces_per_user_rate_limit(monkeypatch) -> None:
    app.dependency_overrides[current_user] = authenticated_user
    monkeypatch.setattr(
        "wanger_architect.calculations.routes.consume_rate_limit",
        AsyncMock(return_value=False),
    )
    try:
        with TestClient(app) as client:
            response = client.post(
                "/api/v1/calculations/area.rectangle",
                json={"inputs": {"width": 2, "height": 3}},
            )
    finally:
        app.dependency_overrides.pop(current_user, None)
    assert response.status_code == 429
    assert response.json()["error"]["code"] == "calculation_rate_limit_exceeded"


def test_calculation_api_fails_closed_when_rate_limiter_is_unavailable(
    monkeypatch,
) -> None:
    app.dependency_overrides[current_user] = authenticated_user
    monkeypatch.setattr(
        "wanger_architect.calculations.routes.consume_rate_limit",
        AsyncMock(side_effect=RuntimeError("redis unavailable")),
    )
    try:
        with TestClient(app) as client:
            response = client.post(
                "/api/v1/calculations/area.rectangle",
                json={"inputs": {"width": 2, "height": 3}},
            )
    finally:
        app.dependency_overrides.pop(current_user, None)
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "calculation_temporarily_unavailable"


@pytest.mark.asyncio
async def test_calculation_history_is_persisted_and_owner_scoped(
    db_session, monkeypatch
) -> None:
    from collections.abc import AsyncIterator

    from httpx import ASGITransport, AsyncClient
    from sqlalchemy import func, select
    from sqlalchemy.ext.asyncio import AsyncSession

    from wanger_architect.calculations.models import CalculationRecord
    from wanger_architect.core.database import get_session
    from wanger_architect.users.models import AuditEvent, User

    owner, other = User(), User()
    db_session.add_all([owner, other])
    await db_session.commit()

    async def override_session() -> AsyncIterator[AsyncSession]:
        yield db_session

    app.dependency_overrides[get_session] = override_session
    app.dependency_overrides[current_user] = lambda: owner
    monkeypatch.setattr(
        "wanger_architect.calculations.routes.consume_rate_limit",
        AsyncMock(return_value=True),
    )
    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            saved = await client.post(
                "/api/v1/calculations/history",
                json={
                    "tool": "area.rectangle",
                    "title": "Living room floor",
                    "inputs": {"width": 5, "height": 4},
                },
            )
            assert saved.status_code == 201
            payload = saved.json()
            assert payload["result"]["outputs"]["area"]["value"] == 20
            record_id = payload["id"]

            listing = await client.get("/api/v1/calculations/history")
            assert listing.status_code == 200
            assert listing.json()["items"][0]["id"] == record_id

            detail = await client.get(f"/api/v1/calculations/history/{record_id}")
            assert detail.status_code == 200
            assert detail.json()["inputs"]["width_m"] == 5

            app.dependency_overrides[current_user] = lambda: other
            foreign = await client.get(f"/api/v1/calculations/history/{record_id}")
            foreign_delete = await client.delete(f"/api/v1/calculations/history/{record_id}")
            assert foreign.status_code == 404
            assert foreign_delete.status_code == 404

            app.dependency_overrides[current_user] = lambda: owner
            deleted = await client.delete(f"/api/v1/calculations/history/{record_id}")
            assert deleted.status_code == 204
            missing = await client.get(f"/api/v1/calculations/history/{record_id}")
            assert missing.status_code == 404

        assert await db_session.scalar(select(func.count(CalculationRecord.id))) == 0
        events = await db_session.scalars(
            select(AuditEvent).where(AuditEvent.event_type.in_(
                ["calculation.saved", "calculation.deleted"]
            ))
        )
        assert len(list(events)) == 2
    finally:
        app.dependency_overrides.pop(get_session, None)
        app.dependency_overrides.pop(current_user, None)
