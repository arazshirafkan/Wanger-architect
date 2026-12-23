from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from wanger_architect.core.database import get_session
from wanger_architect.core.errors import ApplicationError
from wanger_architect.main import app
from wanger_architect.projects.models import Project, ProjectNote, ProjectTask
from wanger_architect.projects.routes import _owned_project
from wanger_architect.users.dependencies import current_user
from wanger_architect.users.models import User
from wanger_architect.users.service import delete_account


@pytest.mark.asyncio
async def test_project_lookup_is_owner_scoped(db_session: AsyncSession) -> None:
    owner, other = User(), User()
    db_session.add_all([owner, other])
    await db_session.flush()
    project = Project(owner_id=owner.id, name="Private house")
    db_session.add(project)
    await db_session.commit()

    assert (await _owned_project(db_session, owner, project.id)).id == project.id
    with pytest.raises(ApplicationError) as error:
        await _owned_project(db_session, other, project.id)
    assert error.value.status_code == 404


@pytest.mark.asyncio
async def test_project_api_crud_archive_notes_tasks_and_isolation(
    db_session: AsyncSession,
) -> None:
    owner, other = User(), User()
    db_session.add_all([owner, other])
    await db_session.commit()

    async def override_session() -> AsyncIterator[AsyncSession]:
        yield db_session

    app.dependency_overrides[get_session] = override_session
    app.dependency_overrides[current_user] = lambda: owner
    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            created = await client.post(
                "/api/v1/projects",
                json={"name": "Community library", "location": "Tehran"},
            )
            assert created.status_code == 201
            project_id = created.json()["id"]
            updated_project = await client.patch(
                f"/api/v1/projects/{project_id}", json={"description": "Public library project"}
            )
            assert updated_project.status_code == 200
            assert updated_project.json()["description"] == "Public library project"
            invalid_project = await client.patch(
                f"/api/v1/projects/{project_id}", json={"status": None}
            )
            assert invalid_project.status_code == 422

            note = await client.post(
                f"/api/v1/projects/{project_id}/notes",
                json={"title": "Design decision", "body": "Keep the central courtyard."},
            )
            assert note.status_code == 201

            task = await client.post(
                f"/api/v1/projects/{project_id}/tasks",
                json={"title": "Survey site", "priority": "high"},
            )
            assert task.status_code == 201
            task_id = task.json()["id"]

            updated = await client.patch(
                f"/api/v1/projects/{project_id}/tasks/{task_id}",
                json={"status": "in_progress"},
            )
            assert updated.status_code == 200
            assert updated.json()["status"] == "in_progress"

            app.dependency_overrides[current_user] = lambda: other
            forbidden = await client.get(f"/api/v1/projects/{project_id}")
            assert forbidden.status_code == 404
            foreign_note = await client.get(f"/api/v1/projects/{project_id}/notes")
            assert foreign_note.status_code == 404

            app.dependency_overrides[current_user] = lambda: owner
            archived = await client.post(f"/api/v1/projects/{project_id}/archive")
            assert archived.status_code == 200
            assert archived.json()["status"] == "archived"
            default_list = await client.get("/api/v1/projects")
            assert all(item["id"] != project_id for item in default_list.json()["items"])
            rejected = await client.post(
                f"/api/v1/projects/{project_id}/tasks",
                json={"title": "Should not be accepted"},
            )
            assert rejected.status_code == 409
            restored = await client.post(f"/api/v1/projects/{project_id}/restore")
            assert restored.status_code == 200
            assert restored.json()["status"] == "active"
    finally:
        app.dependency_overrides.pop(get_session, None)
        app.dependency_overrides.pop(current_user, None)


@pytest.mark.asyncio
async def test_account_deletion_purges_project_content(db_session: AsyncSession) -> None:
    user = User()
    db_session.add(user)
    await db_session.flush()
    project = Project(owner_id=user.id, name="To be deleted")
    db_session.add(project)
    await db_session.flush()
    db_session.add_all([
        ProjectNote(project_id=project.id, owner_id=user.id, title="Note", body="Private"),
        ProjectTask(project_id=project.id, owner_id=user.id, title="Task"),
    ])
    await db_session.commit()

    await delete_account(db_session, user)

    assert await db_session.scalar(select(func.count(Project.id))) == 0
    assert await db_session.scalar(select(func.count(ProjectNote.id))) == 0
    assert await db_session.scalar(select(func.count(ProjectTask.id))) == 0
