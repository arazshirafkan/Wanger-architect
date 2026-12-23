from collections.abc import AsyncIterator
from datetime import UTC, datetime
from uuid import UUID

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from wanger_architect.core.database import get_session
from wanger_architect.documents import routes as file_routes
from wanger_architect.documents.models import StoredFile
from wanger_architect.main import app
from wanger_architect.projects.models import Project
from wanger_architect.users.dependencies import current_user
from wanger_architect.users.models import User
from wanger_architect.users.service import delete_account


class MemoryStorage:
    def __init__(self) -> None:
        self.objects: dict[str, bytes] = {}

    async def put(self, key: str, data: bytes, content_type: str) -> None:
        self.objects[key] = data

    async def get(self, key: str) -> bytes:
        return self.objects[key]

    async def delete(self, key: str) -> None:
        self.objects.pop(key, None)


@pytest.mark.asyncio
async def test_file_upload_download_delete_and_owner_isolation(
    db_session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    owner, other = User(), User()
    db_session.add_all([owner, other])
    await db_session.flush()
    project = Project(owner_id=owner.id, name="File project")
    db_session.add(project)
    await db_session.commit()
    storage = MemoryStorage()
    monkeypatch.setattr(file_routes, "get_storage", lambda: storage)

    async def override_session() -> AsyncIterator[AsyncSession]:
        yield db_session

    app.dependency_overrides[get_session] = override_session
    app.dependency_overrides[current_user] = lambda: owner
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            content = b"%PDF-1.7\nWanger test document"
            uploaded = await client.post(
                "/api/v1/files", files={"upload": ("plan.pdf", content, "application/pdf")},
                data={"project_id": str(project.id)},
            )
            assert uploaded.status_code == 201
            file_id = uploaded.json()["id"]
            assert uploaded.json()["size_bytes"] == len(content)
            assert len(storage.objects) == 1

            downloaded = await client.get(f"/api/v1/files/{file_id}/download")
            assert downloaded.status_code == 200
            assert downloaded.content == content
            assert downloaded.headers["cache-control"] == "private, no-store"

            app.dependency_overrides[current_user] = lambda: other
            foreign = await client.get(f"/api/v1/files/{file_id}/download")
            assert foreign.status_code == 404
            foreign_delete = await client.delete(f"/api/v1/files/{file_id}")
            assert foreign_delete.status_code == 404

            app.dependency_overrides[current_user] = lambda: owner
            invalid = await client.post(
                "/api/v1/files", files={"upload": ("fake.pdf", b"not a pdf", "application/pdf")}
            )
            assert invalid.status_code == 415
            deleted = await client.delete(f"/api/v1/files/{file_id}")
            assert deleted.status_code == 202
            assert deleted.json() == {"status": "pending_deletion"}
            assert len(storage.objects) == 1
            pending = await db_session.scalar(
                select(StoredFile).where(StoredFile.id == UUID(file_id))
            )
            assert pending is not None and pending.status == "pending_deletion"
    finally:
        app.dependency_overrides.pop(get_session, None)
        app.dependency_overrides.pop(current_user, None)


@pytest.mark.asyncio
async def test_account_deletion_queues_external_file_deletion(db_session: AsyncSession) -> None:
    user = User()
    db_session.add(user)
    await db_session.flush()
    record = StoredFile(
        owner_id=user.id, storage_key=f"users/{user.id}/file",
        original_name="plan.pdf", content_type="application/pdf",
        size_bytes=9, sha256="a" * 64,
    )
    db_session.add(record)
    await db_session.commit()
    storage = MemoryStorage()
    storage.objects[record.storage_key] = b"%PDF-1.7"

    await delete_account(db_session, user)

    assert len(storage.objects) == 1
    pending = await db_session.scalar(select(StoredFile).where(StoredFile.id == record.id))
    assert pending is not None and pending.status == "pending_deletion"
    assert pending.owner_id is None
    assert pending.original_name == "pending-deletion"
    assert pending.sha256 == "0" * 64


@pytest.mark.parametrize("status", ["active", "pending_deletion", "deletion_failed"])
@pytest.mark.asyncio
async def test_non_deleted_file_bytes_continue_counting_toward_quota(
    status: str, db_session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    owner = User()
    db_session.add(owner)
    await db_session.flush()
    records = [
        StoredFile(
            owner_id=owner.id,
            storage_key=f"users/{owner.id}/quota-{status}-{index}",
            original_name=f"queued-{index}.pdf",
            content_type="application/pdf",
            size_bytes=file_routes.MAX_FILE_BYTES,
            sha256="a" * 64,
            status=status,
        )
        for index in range(
            file_routes.MAX_USER_STORAGE_BYTES // file_routes.MAX_FILE_BYTES
        )
    ]
    db_session.add_all(records)
    await db_session.commit()
    monkeypatch.setattr(file_routes, "get_storage", lambda: MemoryStorage())

    async def override_session() -> AsyncIterator[AsyncSession]:
        yield db_session

    app.dependency_overrides[get_session] = override_session
    app.dependency_overrides[current_user] = lambda: owner
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                "/api/v1/files",
                files={"upload": ("extra.pdf", b"%PDF-1.7", "application/pdf")},
            )
        assert response.status_code == 413
        assert response.json()["error"]["code"] == "storage_quota_exceeded"
    finally:
        app.dependency_overrides.pop(get_session, None)
        app.dependency_overrides.pop(current_user, None)


@pytest.mark.asyncio
async def test_successful_file_deletion_releases_storage_quota(
    db_session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    owner = User()
    db_session.add(owner)
    await db_session.flush()
    records = [
        StoredFile(
            owner_id=owner.id,
            storage_key=f"users/{owner.id}/quota-file-{index}",
            original_name=f"quota-{index}.pdf",
            content_type="application/pdf",
            size_bytes=file_routes.MAX_FILE_BYTES,
            sha256="b" * 64,
            status="pending_deletion",
            next_deletion_attempt_at=datetime.now(UTC),
        )
        for index in range(
            file_routes.MAX_USER_STORAGE_BYTES // file_routes.MAX_FILE_BYTES
        )
    ]
    db_session.add_all(records)
    await db_session.commit()
    storage = MemoryStorage()
    original_storage_keys = [record.storage_key for record in records]
    for key in original_storage_keys:
        storage.objects[key] = b"%PDF-1.7"
    monkeypatch.setattr(file_routes, "get_storage", lambda: storage)
    from wanger_architect.documents import deletion as file_deletion

    monkeypatch.setattr(file_deletion, "get_storage", lambda: storage)
    await file_deletion.process_pending_file_deletions(db_session)

    deleted_records = list(await db_session.scalars(select(StoredFile).where(
        StoredFile.owner_id.is_(None), StoredFile.status == "deleted"
    )))
    assert len(deleted_records) >= len(records)
    assert all(record.status == "deleted" for record in deleted_records)
    assert all(key not in storage.objects for key in original_storage_keys)

    async def override_session() -> AsyncIterator[AsyncSession]:
        yield db_session

    app.dependency_overrides[get_session] = override_session
    app.dependency_overrides[current_user] = lambda: owner
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                "/api/v1/files",
                files={"upload": ("replacement.pdf", b"%PDF-1.7", "application/pdf")},
            )
        assert response.status_code == 201
    finally:
        app.dependency_overrides.pop(get_session, None)
        app.dependency_overrides.pop(current_user, None)
