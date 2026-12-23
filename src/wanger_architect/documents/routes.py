from __future__ import annotations

import hashlib
import hmac
import re
import uuid
from datetime import UTC, datetime
from pathlib import PurePath
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Header, Query, UploadFile
from fastapi.responses import JSONResponse, Response
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from wanger_architect.core.config import get_settings
from wanger_architect.core.database import get_session
from wanger_architect.core.errors import ApplicationError
from wanger_architect.documents.deletion import (
    process_pending_file_deletions,
    retry_failed_file_deletions,
)
from wanger_architect.documents.models import DocumentGroup, StoredFile
from wanger_architect.documents.schemas import FileOut
from wanger_architect.documents.storage import get_storage
from wanger_architect.projects.routes import _owned_project
from wanger_architect.users.dependencies import current_user
from wanger_architect.users.models import AuditEvent, User

router = APIRouter(prefix="/files", tags=["files"])
MAX_FILE_BYTES = 20 * 1024 * 1024
MAX_USER_STORAGE_BYTES = 200 * 1024 * 1024
ALLOWED_TYPES = {"application/pdf", "image/jpeg", "image/png", "image/webp"}
_SAFE_NAME = re.compile(r"[^A-Za-z0-9._-]+")


def _detect_type(data: bytes) -> str | None:
    if data.startswith(b"%PDF-"):
        return "application/pdf"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        return "image/webp"
    return None


def _safe_filename(name: str) -> str:
    leaf = PurePath(name.replace("\\", "/")).name
    cleaned = _SAFE_NAME.sub("_", leaf).strip("._")
    return (cleaned or "upload")[:180]


def _verify_maintenance_key(supplied: str) -> None:
    expected = get_settings().file_maintenance_secret.get_secret_value()
    if not expected or not hmac.compare_digest(supplied, expected):
        raise ApplicationError("maintenance_unauthorized", "Maintenance authentication failed", 401)


@router.get("", response_model=list[FileOut])
async def list_files(
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
    project_id: UUID | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> list[FileOut]:
    query = select(StoredFile).where(
        StoredFile.owner_id == user.id, StoredFile.status == "active"
    )
    if project_id is not None:
        await _owned_project(session, user, project_id)
        query = query.where(StoredFile.project_id == project_id)
    rows = await session.scalars(
        query.order_by(desc(StoredFile.created_at), desc(StoredFile.id)).limit(limit)
    )
    return [FileOut.model_validate(item) for item in rows]


@router.post("", response_model=FileOut, status_code=201)
async def upload_file(
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
    upload: Annotated[UploadFile, File()],
    project_id: Annotated[UUID | None, Form()] = None,
) -> FileOut:
    if project_id is not None:
        project = await _owned_project(session, user, project_id)
        if project.archived_at is not None:
            raise ApplicationError(
                "project_archived", "Restore the project before adding files", 409
            )
    data = await upload.read(MAX_FILE_BYTES + 1)
    if not data:
        raise ApplicationError("empty_file", "The uploaded file is empty", 422)
    if len(data) > MAX_FILE_BYTES:
        raise ApplicationError("file_too_large", "Maximum file size is 20 MiB", 413)

    # Serialize quota checks per account to prevent concurrent uploads exceeding the cap.
    await session.execute(
        select(func.pg_advisory_xact_lock(func.hashtextextended(f"file-quota:{user.id}", 0)))
    )
    used_bytes = await session.scalar(
        select(func.coalesce(func.sum(StoredFile.size_bytes), 0)).where(
            StoredFile.owner_id == user.id, StoredFile.status != "deleted"
        )
    )
    if int(used_bytes or 0) + len(data) > MAX_USER_STORAGE_BYTES:
        raise ApplicationError(
            "storage_quota_exceeded", "Your 200 MiB file storage quota has been reached", 413
        )

    detected = _detect_type(data)
    if detected not in ALLOWED_TYPES or upload.content_type != detected:
        raise ApplicationError(
            "unsupported_file_type",
            "Only valid PDF, JPEG, PNG and WebP files are accepted",
            415,
        )
    name = _safe_filename(upload.filename or "upload")
    digest = hashlib.sha256(data).hexdigest()
    file_id = uuid.uuid4()
    key = f"users/{user.id}/{file_id}"
    storage = get_storage()
    try:
        await storage.put(key, data, detected)
    except Exception as exc:
        raise ApplicationError(
            "file_storage_unavailable", "File storage is unavailable", 503
        ) from exc

    group = DocumentGroup(owner_id=user.id, project_id=project_id, title=name)
    session.add(group)
    await session.flush()
    record = StoredFile(
        id=file_id,
        owner_id=user.id,
        project_id=project_id,
        document_group_id=group.id,
        version_number=1,
        storage_key=key,
        original_name=name,
        content_type=detected,
        size_bytes=len(data),
        sha256=digest,
    )
    session.add(record)
    session.add(
        AuditEvent(
            actor_user_id=user.id,
            target_user_id=user.id,
            event_type="file.uploaded",
            metadata_json={
                "file_id": str(file_id),
                "project_id": str(project_id) if project_id else None,
                "size_bytes": len(data),
                "content_type": detected,
            },
        )
    )
    try:
        await session.commit()
        await session.refresh(record)
    except Exception:
        await session.rollback()
        try:
            await storage.delete(key)
        except Exception:
            # This rare DB+storage failure window is documented as an operational
            # orphan-reconciliation limitation; do not hide the original DB failure.
            pass
        raise
    return FileOut.model_validate(record)


@router.get("/{file_id}/download")
async def download_file(
    file_id: UUID,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> Response:
    record = await session.scalar(
        select(StoredFile).where(
            StoredFile.id == file_id,
            StoredFile.owner_id == user.id,
            StoredFile.status == "active",
        )
    )
    if record is None:
        raise ApplicationError("file_not_found", "File not found", 404)
    try:
        data = await get_storage().get(record.storage_key)
    except Exception as exc:
        raise ApplicationError(
            "file_storage_unavailable", "File storage is unavailable", 503
        ) from exc
    safe_name = record.original_name.replace('"', "")
    return Response(
        content=data,
        media_type=record.content_type,
        headers={
            "Content-Disposition": f'attachment; filename="{safe_name}"',
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "private, no-store",
        },
    )


@router.delete("/{file_id}", status_code=202)
async def delete_file(
    file_id: UUID,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> Response:
    record = await session.scalar(
        select(StoredFile)
        .where(StoredFile.id == file_id, StoredFile.owner_id == user.id)
        .with_for_update()
    )
    if record is None:
        raise ApplicationError("file_not_found", "File not found", 404)
    if record.status != "active":
        return JSONResponse(status_code=202, content={"status": "pending_deletion"})
    now = datetime.now(UTC)
    record.status = "pending_deletion"
    record.deletion_requested_at = now
    record.next_deletion_attempt_at = now
    session.add(
        AuditEvent(
            actor_user_id=user.id,
            target_user_id=user.id,
            event_type="file.deletion_requested",
            metadata_json={
                "file_id": str(file_id),
                "project_id": str(record.project_id) if record.project_id else None,
            },
        )
    )
    await session.commit()
    return JSONResponse(status_code=202, content={"status": "pending_deletion"})


@router.post("/maintenance/deletions")
async def run_file_deletion_maintenance(
    session: Annotated[AsyncSession, Depends(get_session)],
    maintenance_key: Annotated[str, Header(alias="X-Wanger-File-Maintenance-Key")],
    batch_size: Annotated[int, Query(ge=1, le=100)] = 25,
) -> dict[str, int]:
    _verify_maintenance_key(maintenance_key)
    return await process_pending_file_deletions(session, batch_size=batch_size)


@router.post("/maintenance/deletions/retry-failed")
async def retry_failed_deletions(
    session: Annotated[AsyncSession, Depends(get_session)],
    maintenance_key: Annotated[str, Header(alias="X-Wanger-File-Maintenance-Key")],
    limit: Annotated[int, Query(ge=1, le=100)] = 100,
) -> dict[str, int]:
    _verify_maintenance_key(maintenance_key)
    return {"requeued": await retry_failed_file_deletions(session, limit=limit)}
