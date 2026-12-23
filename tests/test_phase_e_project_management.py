from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from wanger_architect.core.database import get_session
from wanger_architect.documents.models import StoredFile
from wanger_architect.main import app
from wanger_architect.projects.models import Project
from wanger_architect.users.dependencies import current_user
from wanger_architect.users.models import AuditEvent, User


@pytest.mark.asyncio
async def test_phase_e_hierarchy_dashboard_schedule_and_report(
    db_session: AsyncSession,
) -> None:
    owner = User()
    db_session.add(owner)
    await db_session.commit()

    async def override_session() -> AsyncIterator[AsyncSession]:
        yield db_session

    app.dependency_overrides[get_session] = override_session
    app.dependency_overrides[current_user] = lambda: owner
    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            start = datetime.now(UTC)
            due = start + timedelta(days=14)
            root_response = await client.post(
                "/api/v1/projects",
                json={
                    "name": "Residential complex",
                    "start_at": start.isoformat(),
                    "due_at": due.isoformat(),
                },
            )
            assert root_response.status_code == 201
            root_id = root_response.json()["id"]
            invalid_project_update = await client.patch(
                f"/api/v1/projects/{root_id}",
                json={"due_at": (start - timedelta(days=1)).isoformat()},
            )
            assert invalid_project_update.status_code == 422
            naive_schedule = await client.post(
                "/api/v1/projects",
                json={"name": "Naive timestamp", "start_at": "2026-12-24T10:00:00"},
            )
            assert naive_schedule.status_code == 422

            child_response = await client.post(
                "/api/v1/projects",
                json={"name": "Landscape package", "parent_project_id": root_id},
            )
            assert child_response.status_code == 201
            child_id = child_response.json()["id"]
            assert child_response.json()["parent_project_id"] == root_id

            children = await client.get(f"/api/v1/projects/{root_id}/subprojects")
            assert children.status_code == 200
            assert [item["id"] for item in children.json()] == [child_id]

            task_response = await client.post(
                f"/api/v1/projects/{root_id}/tasks",
                json={
                    "title": "Issue concept package",
                    "priority": "high",
                    "start_at": start.isoformat(),
                    "due_at": due.isoformat(),
                    "estimated_hours": 12.5,
                },
            )
            assert task_response.status_code == 201
            task_id = task_response.json()["id"]

            done = await client.patch(
                f"/api/v1/projects/{root_id}/tasks/{task_id}",
                json={"status": "done", "actual_hours": 10},
            )
            assert done.status_code == 200
            assert done.json()["completed_at"] is not None
            assert float(done.json()["actual_hours"]) == 10
            invalid_effort = await client.patch(
                f"/api/v1/projects/{root_id}/tasks/{task_id}",
                json={"actual_hours": -1},
            )
            assert invalid_effort.status_code == 422

            report = await client.get(f"/api/v1/projects/{root_id}/report")
            assert report.status_code == 200
            assert report.json()["total_tasks"] == 1
            assert report.json()["done_tasks"] == 1
            assert report.json()["completion_percent"] == 100
            assert report.json()["estimated_hours"] == 12.5
            assert report.json()["actual_hours"] == 10

            activity = await client.get(f"/api/v1/projects/{root_id}/activity")
            assert activity.status_code == 200
            assert any(item["event_type"] == "project.created" for item in activity.json())
            assert any(item["event_type"] == "project.task_created" for item in activity.json())

            dashboard = await client.get("/api/v1/projects/overview/dashboard")
            assert dashboard.status_code == 200
            assert dashboard.json()["total_projects"] == 2
            assert dashboard.json()["total_tasks"] == 1
            assert dashboard.json()["completion_percent"] == 100

            invalid = await client.post(
                f"/api/v1/projects/{root_id}/tasks",
                json={
                    "title": "Invalid schedule",
                    "start_at": due.isoformat(),
                    "due_at": start.isoformat(),
                },
            )
            assert invalid.status_code == 422

            blocked_archive = await client.post(f"/api/v1/projects/{root_id}/archive")
            assert blocked_archive.status_code == 409
            archived_child = await client.post(f"/api/v1/projects/{child_id}/archive")
            assert archived_child.status_code == 200
            archived_parent = await client.post(f"/api/v1/projects/{root_id}/archive")
            assert archived_parent.status_code == 200

            too_deep = await client.post(
                "/api/v1/projects",
                json={"name": "Third level", "parent_project_id": child_id},
            )
            assert too_deep.status_code == 422
    finally:
        app.dependency_overrides.pop(get_session, None)
        app.dependency_overrides.pop(current_user, None)


@pytest.mark.asyncio
async def test_phase_e_subproject_parent_is_owner_scoped(
    db_session: AsyncSession,
) -> None:
    owner, other = User(), User()
    db_session.add_all([owner, other])
    await db_session.flush()
    parent = Project(owner_id=owner.id, name="Owner project")
    db_session.add(parent)
    await db_session.commit()

    async def override_session() -> AsyncIterator[AsyncSession]:
        yield db_session

    app.dependency_overrides[get_session] = override_session
    app.dependency_overrides[current_user] = lambda: other
    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            response = await client.post(
                "/api/v1/projects",
                json={"name": "Foreign child", "parent_project_id": str(parent.id)},
            )
            assert response.status_code == 404
    finally:
        app.dependency_overrides.pop(get_session, None)
        app.dependency_overrides.pop(current_user, None)



@pytest.mark.asyncio
async def test_phase_e_project_documents_are_owner_scoped(
    db_session: AsyncSession,
) -> None:
    owner, other = User(), User()
    db_session.add_all([owner, other])
    await db_session.flush()
    project = Project(owner_id=owner.id, name="Documented project")
    db_session.add(project)
    await db_session.flush()
    db_session.add(
        AuditEvent(
            actor_user_id=owner.id,
            target_user_id=owner.id,
            event_type="file.uploaded",
            metadata_json={"project_id": str(project.id), "file_id": "phase-e-test"},
        )
    )
    db_session.add(
        StoredFile(
            owner_id=owner.id,
            project_id=project.id,
            storage_key=f"users/{owner.id}/phase-e-test",
            original_name="concept.pdf",
            content_type="application/pdf",
            size_bytes=128,
            sha256="a" * 64,
        )
    )
    await db_session.commit()

    async def override_session() -> AsyncIterator[AsyncSession]:
        yield db_session

    app.dependency_overrides[get_session] = override_session
    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            app.dependency_overrides[current_user] = lambda: owner
            own = await client.get(f"/api/v1/projects/{project.id}/documents")
            assert own.status_code == 200
            assert own.json()[0]["name"] == "concept.pdf"
            own_activity = await client.get(f"/api/v1/projects/{project.id}/activity")
            assert own_activity.status_code == 200
            assert own_activity.json()[0]["event_type"] == "file.uploaded"

            app.dependency_overrides[current_user] = lambda: other
            foreign = await client.get(f"/api/v1/projects/{project.id}/documents")
            assert foreign.status_code == 404
    finally:
        app.dependency_overrides.pop(get_session, None)
        app.dependency_overrides.pop(current_user, None)
