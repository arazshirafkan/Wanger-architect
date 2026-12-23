from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import desc, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from wanger_architect.core.database import get_session
from wanger_architect.core.errors import ApplicationError
from wanger_architect.documents.models import StoredFile
from wanger_architect.projects.models import Project, ProjectNote, ProjectTask
from wanger_architect.projects.schemas import (
    NoteCreate,
    NoteOut,
    ProjectActivityOut,
    ProjectCreate,
    ProjectDashboardOut,
    ProjectListOut,
    ProjectOut,
    ProjectReportOut,
    ProjectUpdate,
    TaskCreate,
    TaskOut,
    TaskUpdate,
)
from wanger_architect.users.dependencies import current_user
from wanger_architect.users.models import AuditEvent, User

router = APIRouter(prefix="/projects", tags=["projects"])


async def _owned_project(
    session: AsyncSession, user: User, project_id: UUID, *, lock: bool = False
) -> Project:
    query = select(Project).where(Project.id == project_id, Project.owner_id == user.id)
    if lock:
        query = query.with_for_update()
    project = await session.scalar(query)
    if project is None:
        raise ApplicationError("project_not_found", "Project not found", 404)
    return project


def _audit(user: User, event: str, project: Project) -> AuditEvent:
    return AuditEvent(
        actor_user_id=user.id, target_user_id=user.id, event_type=event,
        metadata_json={"project_id": str(project.id)},
    )


def _active(project: Project) -> None:
    if project.archived_at is not None:
        raise ApplicationError("project_archived", "Restore the project before editing it", 409)


@router.get("", response_model=ProjectListOut)
async def list_projects(
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
    include_archived: bool = False,
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
    offset: Annotated[int, Query(ge=0, le=10_000)] = 0,
) -> ProjectListOut:
    query = select(Project).where(Project.owner_id == user.id)
    if not include_archived:
        query = query.where(Project.archived_at.is_(None))
    rows = await session.scalars(
        query.order_by(desc(Project.updated_at), desc(Project.id)).limit(limit).offset(offset)
    )
    return ProjectListOut(
        items=[ProjectOut.model_validate(x) for x in rows],
        limit=limit,
        offset=offset,
    )


@router.post("", response_model=ProjectOut, status_code=201)
async def create_project(
    payload: ProjectCreate,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> ProjectOut:
    values = payload.model_dump()
    parent_id = values.get("parent_project_id")
    if parent_id is not None:
        parent = await _owned_project(session, user, parent_id)
        if parent.parent_project_id is not None:
            raise ApplicationError(
                "project_hierarchy_too_deep",
                "Subprojects may only be one level deep",
                422,
            )
        _active(parent)
    project = Project(owner_id=user.id, **values)
    session.add(project)
    await session.flush()
    session.add(_audit(user, "project.created", project))
    await session.commit()
    await session.refresh(project)
    return ProjectOut.model_validate(project)


@router.get("/{project_id}", response_model=ProjectOut)
async def get_project(
    project_id: UUID, user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> ProjectOut:
    return ProjectOut.model_validate(await _owned_project(session, user, project_id))


@router.patch("/{project_id}", response_model=ProjectOut)
async def update_project(
    project_id: UUID, payload: ProjectUpdate,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> ProjectOut:
    project = await _owned_project(session, user, project_id, lock=True)
    _active(project)
    changes = payload.model_dump(exclude_unset=True)
    if changes.get("name", "valid") is None or changes.get("status", "valid") is None:
        raise ApplicationError(
            "invalid_project_field", "Project name and status cannot be empty", 422
        )
    effective_start = changes.get("start_at", project.start_at)
    effective_due = changes.get("due_at", project.due_at)
    if effective_start and effective_due and effective_due < effective_start:
        raise ApplicationError(
            "invalid_project_schedule", "Project due date must not be before its start date", 422
        )
    for key, value in changes.items():
        setattr(project, key, value)
    project.updated_at = datetime.now(UTC)
    session.add(_audit(user, "project.updated", project))
    await session.commit()
    await session.refresh(project)
    return ProjectOut.model_validate(project)


@router.post("/{project_id}/archive", response_model=ProjectOut)
async def archive_project(
    project_id: UUID, user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> ProjectOut:
    project = await _owned_project(session, user, project_id, lock=True)
    if project.archived_at is None:
        if project.parent_project_id is None:
            active_children = await session.scalar(
                select(func.count(Project.id)).where(
                    Project.parent_project_id == project.id,
                    Project.archived_at.is_(None),
                )
            )
            if active_children:
                raise ApplicationError(
                    "active_subprojects_exist",
                    "Archive all subprojects before archiving the parent project",
                    409,
                )
        project.archived_at = datetime.now(UTC)
        project.status = "archived"
        project.updated_at = project.archived_at
        session.add(_audit(user, "project.archived", project))
        await session.commit()
        await session.refresh(project)
    return ProjectOut.model_validate(project)


@router.post("/{project_id}/restore", response_model=ProjectOut)
async def restore_project(
    project_id: UUID, user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> ProjectOut:
    project = await _owned_project(session, user, project_id, lock=True)
    if project.archived_at is not None:
        project.archived_at = None
        project.status = "active"
        project.updated_at = datetime.now(UTC)
        session.add(_audit(user, "project.restored", project))
        await session.commit()
        await session.refresh(project)
    return ProjectOut.model_validate(project)


@router.get("/{project_id}/notes", response_model=list[NoteOut])
async def list_notes(
    project_id: UUID, user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> list[NoteOut]:
    await _owned_project(session, user, project_id)
    rows = await session.scalars(
        select(ProjectNote).where(
            ProjectNote.project_id == project_id, ProjectNote.owner_id == user.id
        ).order_by(desc(ProjectNote.created_at), desc(ProjectNote.id)).limit(limit)
    )
    return [NoteOut.model_validate(x) for x in rows]


@router.post("/{project_id}/notes", response_model=NoteOut, status_code=201)
async def create_note(
    project_id: UUID, payload: NoteCreate,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> NoteOut:
    project = await _owned_project(session, user, project_id)
    _active(project)
    note = ProjectNote(project_id=project.id, owner_id=user.id, **payload.model_dump())
    session.add(note)
    session.add(_audit(user, "project.note_created", project))
    project.updated_at = datetime.now(UTC)
    await session.commit()
    await session.refresh(note)
    return NoteOut.model_validate(note)


@router.delete("/{project_id}/notes/{note_id}", status_code=204)
async def delete_note(
    project_id: UUID, note_id: UUID, user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> Response:
    project = await _owned_project(session, user, project_id)
    note = await session.scalar(select(ProjectNote).where(
        ProjectNote.id == note_id, ProjectNote.project_id == project.id,
        ProjectNote.owner_id == user.id,
    ))
    if note is None:
        raise ApplicationError("project_note_not_found", "Project note not found", 404)
    await session.delete(note)
    session.add(_audit(user, "project.note_deleted", project))
    project.updated_at = datetime.now(UTC)
    await session.commit()
    return Response(status_code=204)


@router.get("/{project_id}/tasks", response_model=list[TaskOut])
async def list_tasks(
    project_id: UUID, user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
    status: str | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> list[TaskOut]:
    await _owned_project(session, user, project_id)
    query = select(ProjectTask).where(
        ProjectTask.project_id == project_id, ProjectTask.owner_id == user.id
    )
    if status is not None:
        if status not in {"todo", "in_progress", "done"}:
            raise ApplicationError("invalid_task_status", "Unsupported task status", 422)
        query = query.where(ProjectTask.status == status)
    rows = await session.scalars(
        query.order_by(
            ProjectTask.due_at.asc().nulls_last(), desc(ProjectTask.created_at)
        ).limit(limit)
    )
    return [TaskOut.model_validate(x) for x in rows]


@router.post("/{project_id}/tasks", response_model=TaskOut, status_code=201)
async def create_task(
    project_id: UUID, payload: TaskCreate,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> TaskOut:
    project = await _owned_project(session, user, project_id)
    _active(project)
    task = ProjectTask(project_id=project.id, owner_id=user.id, **payload.model_dump())
    if task.status == "done":
        task.completed_at = datetime.now(UTC)
    session.add(task)
    session.add(_audit(user, "project.task_created", project))
    project.updated_at = datetime.now(UTC)
    await session.commit()
    await session.refresh(task)
    return TaskOut.model_validate(task)


@router.patch("/{project_id}/tasks/{task_id}", response_model=TaskOut)
async def update_task(
    project_id: UUID, task_id: UUID, payload: TaskUpdate,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> TaskOut:
    project = await _owned_project(session, user, project_id, lock=True)
    _active(project)
    task = await session.scalar(select(ProjectTask).where(
        ProjectTask.id == task_id, ProjectTask.project_id == project.id,
        ProjectTask.owner_id == user.id,
    ).with_for_update())
    if task is None:
        raise ApplicationError("project_task_not_found", "Project task not found", 404)
    changes = payload.model_dump(exclude_unset=True)
    if any(changes.get(key, "valid") is None for key in ("title", "status", "priority")):
        raise ApplicationError("invalid_task_field", "Required task fields cannot be empty", 422)
    effective_start = changes.get("start_at", task.start_at)
    effective_due = changes.get("due_at", task.due_at)
    if effective_start and effective_due and effective_due < effective_start:
        raise ApplicationError(
            "invalid_task_schedule", "Task due date must not be before its start date", 422
        )
    for key, value in changes.items():
        setattr(task, key, value)
    if changes.get("status") == "done" and task.completed_at is None:
        task.completed_at = datetime.now(UTC)
    elif changes.get("status") in {"todo", "in_progress"}:
        task.completed_at = None
    task.updated_at = datetime.now(UTC)
    project.updated_at = task.updated_at
    session.add(_audit(user, "project.task_updated", project))
    await session.commit()
    await session.refresh(task)
    return TaskOut.model_validate(task)


@router.delete("/{project_id}/tasks/{task_id}", status_code=204)
async def delete_task(
    project_id: UUID, task_id: UUID, user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> Response:
    project = await _owned_project(session, user, project_id)
    task = await session.scalar(select(ProjectTask).where(
        ProjectTask.id == task_id, ProjectTask.project_id == project.id,
        ProjectTask.owner_id == user.id,
    ))
    if task is None:
        raise ApplicationError("project_task_not_found", "Project task not found", 404)
    await session.delete(task)
    session.add(_audit(user, "project.task_deleted", project))
    project.updated_at = datetime.now(UTC)
    await session.commit()
    return Response(status_code=204)

 
@router.get("/overview/dashboard", response_model=ProjectDashboardOut)
async def project_dashboard(
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> ProjectDashboardOut:
    project_rows = list(await session.scalars(
        select(Project).where(Project.owner_id == user.id)
    ))
    active_ids = [p.id for p in project_rows if p.archived_at is None]
    task_rows = []
    if active_ids:
        task_rows = list(await session.scalars(
            select(ProjectTask).where(
                ProjectTask.owner_id == user.id,
                ProjectTask.project_id.in_(active_ids),
            )
        ))
    now = datetime.now(UTC)
    total_tasks = len(task_rows)
    done_tasks = sum(task.status == "done" for task in task_rows)
    upcoming = await session.scalars(
        select(ProjectTask)
        .join(Project, Project.id == ProjectTask.project_id)
        .where(
            ProjectTask.owner_id == user.id,
            Project.archived_at.is_(None),
            ProjectTask.status != "done",
            ProjectTask.due_at.is_not(None),
            ProjectTask.due_at >= now,
        )
        .order_by(ProjectTask.due_at.asc())
        .limit(10)
    )
    return ProjectDashboardOut(
        total_projects=len(project_rows),
        active_projects=sum(p.archived_at is None and p.status == "active" for p in project_rows),
        paused_projects=sum(p.archived_at is None and p.status == "paused" for p in project_rows),
        completed_projects=sum(
            p.archived_at is None and p.status == "completed" for p in project_rows
        ),
        archived_projects=sum(p.archived_at is not None for p in project_rows),
        total_tasks=total_tasks,
        todo_tasks=sum(t.status == "todo" for t in task_rows),
        in_progress_tasks=sum(t.status == "in_progress" for t in task_rows),
        done_tasks=done_tasks,
        overdue_tasks=sum(
            t.status != "done" and t.due_at is not None and t.due_at < now
            for t in task_rows
        ),
        completion_percent=round(done_tasks * 100 / total_tasks, 1) if total_tasks else 0.0,
        upcoming_tasks=[TaskOut.model_validate(t) for t in upcoming],
    )


@router.get("/{project_id}/subprojects", response_model=list[ProjectOut])
async def list_subprojects(
    project_id: UUID,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> list[ProjectOut]:
    await _owned_project(session, user, project_id)
    rows = await session.scalars(
        select(Project).where(
            Project.owner_id == user.id,
            Project.parent_project_id == project_id,
        ).order_by(Project.created_at.asc())
    )
    return [ProjectOut.model_validate(item) for item in rows]


@router.get("/{project_id}/documents")
async def list_project_documents(
    project_id: UUID,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> list[dict[str, object]]:
    await _owned_project(session, user, project_id)
    latest_file = aliased(StoredFile)
    latest_version = (
        select(func.max(latest_file.version_number))
        .where(
            func.coalesce(latest_file.document_group_id, latest_file.id)
            == func.coalesce(StoredFile.document_group_id, StoredFile.id),
            latest_file.owner_id == user.id,
            latest_file.status == "active",
        )
        .scalar_subquery()
    )
    rows = await session.scalars(
        select(StoredFile).where(
            StoredFile.project_id == project_id,
            StoredFile.owner_id == user.id,
            StoredFile.status == "active",
            StoredFile.version_number == latest_version,
        ).order_by(desc(StoredFile.created_at))
    )
    return [
        {
            "id": str(item.id),
            "name": item.original_name,
            "content_type": item.content_type,
            "size_bytes": item.size_bytes,
            "created_at": item.created_at,
        }
        for item in rows
    ]


@router.get("/{project_id}/report", response_model=ProjectReportOut)
async def project_progress_report(
    project_id: UUID,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> ProjectReportOut:
    project = await _owned_project(session, user, project_id)
    tasks = list(await session.scalars(
        select(ProjectTask).where(
            ProjectTask.project_id == project_id,
            ProjectTask.owner_id == user.id,
        )
    ))
    notes_count = int(await session.scalar(
        select(func.count(ProjectNote.id)).where(
            ProjectNote.project_id == project_id,
            ProjectNote.owner_id == user.id,
        )
    ) or 0)
    documents_count = int(await session.scalar(
        select(
            func.count(
                func.distinct(func.coalesce(StoredFile.document_group_id, StoredFile.id))
            )
        ).where(
            StoredFile.project_id == project_id,
            StoredFile.owner_id == user.id,
            StoredFile.status == "active",
        )
    ) or 0)
    now = datetime.now(UTC)
    done = sum(task.status == "done" for task in tasks)
    return ProjectReportOut(
        project=ProjectOut.model_validate(project),
        total_tasks=len(tasks),
        todo_tasks=sum(task.status == "todo" for task in tasks),
        in_progress_tasks=sum(task.status == "in_progress" for task in tasks),
        done_tasks=done,
        overdue_tasks=sum(
            task.status != "done" and task.due_at is not None and task.due_at < now
            for task in tasks
        ),
        completion_percent=round(done * 100 / len(tasks), 1) if tasks else 0.0,
        estimated_hours=sum(float(task.estimated_hours or 0) for task in tasks),
        actual_hours=sum(float(task.actual_hours or 0) for task in tasks),
        documents_count=documents_count,
        notes_count=notes_count,
        generated_at=now,
    )


@router.get("/{project_id}/activity", response_model=list[ProjectActivityOut])
async def project_activity(
    project_id: UUID,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> list[ProjectActivityOut]:
    await _owned_project(session, user, project_id)
    rows = await session.scalars(
        select(AuditEvent).where(
            AuditEvent.target_user_id == user.id,
            or_(
                AuditEvent.event_type.like("project.%"),
                AuditEvent.event_type.like("file.%"),
            ),
            AuditEvent.metadata_json["project_id"].as_string() == str(project_id),
        ).order_by(desc(AuditEvent.created_at), desc(AuditEvent.id)).limit(limit)
    )
    return [
        ProjectActivityOut(
            id=row.id,
            event_type=row.event_type,
            project_id=project_id,
            occurred_at=row.created_at,
        )
        for row in rows
    ]
