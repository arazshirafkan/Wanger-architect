from __future__ import annotations

import asyncio
import hashlib
import uuid
from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, Query, UploadFile
from fastapi.responses import Response
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from wanger_architect.core.database import get_session
from wanger_architect.core.errors import ApplicationError
from wanger_architect.documents.models import DocumentGroup, StoredFile
from wanger_architect.documents.processing import (
    ProcessingFailed,
    ProcessingUnavailable,
    analyze_drawing_text,
    extract_document,
)
from wanger_architect.documents.routes import (
    ALLOWED_TYPES,
    MAX_FILE_BYTES,
    MAX_USER_STORAGE_BYTES,
    _detect_type,
    _safe_filename,
)
from wanger_architect.documents.schemas import FileOut
from wanger_architect.documents.storage import get_storage
from wanger_architect.projects.routes import _owned_project
from wanger_architect.users.dependencies import current_user
from wanger_architect.users.models import AuditEvent, User

router = APIRouter(prefix="/files", tags=["documents"])


async def _owned_file(session: AsyncSession, user: User, file_id: UUID) -> StoredFile:
    record = await session.scalar(
        select(StoredFile).where(
            StoredFile.id == file_id,
            StoredFile.owner_id == user.id,
            StoredFile.status == "active",
        )
    )
    if record is None:
        raise ApplicationError("file_not_found", "File not found", 404)
    return record


async def _ensure_group(session: AsyncSession, user: User, record: StoredFile) -> DocumentGroup:
    if record.document_group_id is not None:
        group = await session.scalar(
            select(DocumentGroup).where(
                DocumentGroup.id == record.document_group_id,
                DocumentGroup.owner_id == user.id,
            )
        )
        if group is not None:
            return group
    group = DocumentGroup(
        owner_id=user.id,
        project_id=record.project_id,
        title=record.original_name,
    )
    session.add(group)
    await session.flush()
    record.document_group_id = group.id
    record.version_number = 1
    return group


async def _check_quota(session: AsyncSession, user: User, size: int) -> None:
    await session.execute(
        select(func.pg_advisory_xact_lock(func.hashtextextended(f"file-quota:{user.id}", 0)))
    )
    used = await session.scalar(
        select(func.coalesce(func.sum(StoredFile.size_bytes), 0)).where(
            StoredFile.owner_id == user.id, StoredFile.status != "deleted"
        )
    )
    if int(used or 0) + size > MAX_USER_STORAGE_BYTES:
        raise ApplicationError(
            "storage_quota_exceeded", "Your 200 MiB file storage quota has been reached", 413
        )


async def _create_version(
    session: AsyncSession,
    user: User,
    group: DocumentGroup,
    *,
    data: bytes,
    name: str,
    content_type: str,
) -> StoredFile:
    if not data:
        raise ApplicationError("empty_file", "The uploaded file is empty", 422)
    if len(data) > MAX_FILE_BYTES:
        raise ApplicationError("file_too_large", "Maximum file size is 20 MiB", 413)
    detected = _detect_type(data)
    if detected not in ALLOWED_TYPES or detected != content_type:
        raise ApplicationError(
            "unsupported_file_type", "Only valid PDF, JPEG, PNG and WebP files are accepted", 415
        )
    await _check_quota(session, user, len(data))
    current = await session.scalar(
        select(func.coalesce(func.max(StoredFile.version_number), 0)).where(
            StoredFile.document_group_id == group.id
        )
    )
    file_id = uuid.uuid4()
    key = f"users/{user.id}/{file_id}"
    storage = get_storage()
    try:
        await storage.put(key, data, detected)
    except Exception as exc:
        raise ApplicationError(
            "file_storage_unavailable", "File storage is unavailable", 503
        ) from exc
    record = StoredFile(
        id=file_id,
        owner_id=user.id,
        project_id=group.project_id,
        document_group_id=group.id,
        version_number=int(current or 0) + 1,
        storage_key=key,
        original_name=name,
        content_type=detected,
        size_bytes=len(data),
        sha256=hashlib.sha256(data).hexdigest(),
    )
    session.add(record)
    session.add(AuditEvent(
        actor_user_id=user.id,
        target_user_id=user.id,
        event_type="file.version_created",
        metadata_json={"file_id": str(file_id), "document_group_id": str(group.id),
                       "version_number": record.version_number},
    ))
    group.updated_at = datetime.now(UTC)
    try:
        await session.commit()
        await session.refresh(record)
    except Exception:
        await session.rollback()
        try:
            await storage.delete(key)
        except Exception:
            pass
        raise
    return record


@router.get("/search", response_model=list[FileOut])
async def search_documents(
    q: Annotated[str, Query(min_length=2, max_length=100)],
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
    limit: Annotated[int, Query(ge=1, le=50)] = 25,
) -> list[FileOut]:
    term = q.strip()
    if len(term) < 2:
        raise ApplicationError("search_query_too_short", "Enter at least two characters", 422)
    escaped = term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    rows = await session.scalars(
        select(StoredFile).where(
            StoredFile.owner_id == user.id,
            StoredFile.status == "active",
            (StoredFile.original_name.ilike(f"%{escaped}%", escape="\\"))
            | (StoredFile.extracted_text.ilike(f"%{escaped}%", escape="\\")),
        ).order_by(desc(StoredFile.created_at)).limit(limit)
    )
    return [FileOut.model_validate(item) for item in rows]


@router.get("/{file_id}/preview")
async def preview_document(
    file_id: UUID,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> Response:
    record = await _owned_file(session, user, file_id)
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
            "Content-Disposition": f'inline; filename="{safe_name}"',
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "private, no-store",
        },
    )


@router.post("/{file_id}/extract")
async def extract_file_text(
    file_id: UUID,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
    run_ocr: bool = True,
) -> dict[str, object]:
    record = await _owned_file(session, user, file_id)
    try:
        data = await get_storage().get(record.storage_key)
        result = await asyncio.to_thread(
            extract_document, data, record.content_type, run_ocr=run_ocr
        )
    except ProcessingUnavailable as exc:
        record.extraction_status = "ocr_unavailable"
        record.extraction_error = str(exc)[:100]
        await session.commit()
        raise ApplicationError(
            "document_processor_unavailable",
            "Required local document processor is unavailable", 503,
        ) from exc
    except ProcessingFailed as exc:
        record.extraction_status = "failed"
        record.extraction_error = str(exc)[:100]
        await session.commit()
        raise ApplicationError(
            "document_processing_failed", "The document could not be processed safely", 422
        ) from exc
    except Exception as exc:
        raise ApplicationError(
            "file_storage_unavailable", "File storage is unavailable", 503
        ) from exc
    record.extracted_text = result.text
    record.extraction_status = result.status
    record.extraction_error = None
    record.extracted_at = datetime.now(UTC)
    record.page_count = result.page_count
    record.metadata_json = result.metadata
    session.add(AuditEvent(
        actor_user_id=user.id, target_user_id=user.id, event_type="file.text_extracted",
        metadata_json={"file_id": str(file_id), "status": result.status,
                       "characters": len(result.text)},
    ))
    await session.commit()
    return {
        "file_id": str(record.id), "status": result.status, "text": result.text,
        "page_count": result.page_count, "metadata": result.metadata,
    }


@router.get("/{file_id}/text")
async def get_extracted_text(
    file_id: UUID,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> dict[str, object]:
    record = await _owned_file(session, user, file_id)
    return {
        "file_id": str(record.id), "status": record.extraction_status,
        "text": record.extracted_text or "", "page_count": record.page_count,
        "extracted_at": record.extracted_at,
    }


@router.post("/{file_id}/analyze-drawing")
async def analyze_drawing(
    file_id: UUID,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> dict[str, object]:
    record = await _owned_file(session, user, file_id)
    if record.extracted_text is None:
        try:
            data = await get_storage().get(record.storage_key)
            result = await asyncio.to_thread(
                extract_document, data, record.content_type, run_ocr=True
            )
        except (ProcessingFailed, ProcessingUnavailable) as exc:
            raise ApplicationError(
                "drawing_analysis_unavailable", "Drawing text extraction is unavailable", 422
            ) from exc
        except Exception as exc:
            raise ApplicationError(
                "file_storage_unavailable", "File storage is unavailable", 503
            ) from exc
        record.extracted_text = result.text
        record.extraction_status = result.status
        record.extracted_at = datetime.now(UTC)
        record.page_count = result.page_count
        record.metadata_json = result.metadata
    analysis = analyze_drawing_text(record.extracted_text or "", record.page_count)
    session.add(AuditEvent(
        actor_user_id=user.id, target_user_id=user.id, event_type="file.drawing_analyzed",
        metadata_json={"file_id": str(file_id), "drawing_types": analysis["drawing_types"]},
    ))
    await session.commit()
    return {"file_id": str(file_id), "analysis": analysis}


@router.get("/{file_id}/versions", response_model=list[FileOut])
async def list_file_versions(
    file_id: UUID,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> list[FileOut]:
    record = await _owned_file(session, user, file_id)
    if record.document_group_id is None:
        return [FileOut.model_validate(record)]
    rows = await session.scalars(
        select(StoredFile).where(
            StoredFile.document_group_id == record.document_group_id,
            StoredFile.owner_id == user.id,
            StoredFile.status == "active",
        ).order_by(StoredFile.version_number.desc())
    )
    return [FileOut.model_validate(item) for item in rows]


@router.post("/{file_id}/versions", response_model=FileOut, status_code=201)
async def upload_file_version(
    file_id: UUID,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
    upload: Annotated[UploadFile, File()],
) -> FileOut:
    record = await _owned_file(session, user, file_id)
    if record.project_id is not None:
        project = await _owned_project(session, user, record.project_id)
        if project.archived_at is not None:
            raise ApplicationError(
                "project_archived", "Restore the project before adding versions", 409
            )
    data = await upload.read(MAX_FILE_BYTES + 1)
    if not data:
        raise ApplicationError("empty_file", "The uploaded file is empty", 422)
    if len(data) > MAX_FILE_BYTES:
        raise ApplicationError("file_too_large", "Maximum file size is 20 MiB", 413)
    group = await _ensure_group(session, user, record)
    created = await _create_version(
        session, user, group, data=data,
        name=_safe_filename(upload.filename or record.original_name),
        content_type=upload.content_type or "",
    )
    return FileOut.model_validate(created)


@router.post("/{file_id}/versions/{version_id}/restore", response_model=FileOut, status_code=201)
async def restore_file_version(
    file_id: UUID,
    version_id: UUID,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> FileOut:
    record = await _owned_file(session, user, file_id)
    if record.document_group_id is None:
        raise ApplicationError("version_not_found", "Document version not found", 404)
    source = await session.scalar(
        select(StoredFile).where(
            StoredFile.id == version_id,
            StoredFile.document_group_id == record.document_group_id,
            StoredFile.owner_id == user.id,
            StoredFile.status == "active",
        )
    )
    if source is None:
        raise ApplicationError("version_not_found", "Document version not found", 404)
    group = await session.scalar(
        select(DocumentGroup).where(
            DocumentGroup.id == record.document_group_id,
            DocumentGroup.owner_id == user.id,
        )
    )
    if group is None:
        raise ApplicationError("document_not_found", "Document not found", 404)
    if group.project_id is not None:
        project = await _owned_project(session, user, group.project_id)
        if project.archived_at is not None:
            raise ApplicationError(
                "project_archived", "Restore the project before restoring versions", 409
            )
    try:
        data = await get_storage().get(source.storage_key)
    except Exception as exc:
        raise ApplicationError(
            "file_storage_unavailable", "File storage is unavailable", 503
        ) from exc
    created = await _create_version(
        session, user, group, data=data,
        name=source.original_name, content_type=source.content_type,
    )
    return FileOut.model_validate(created)
