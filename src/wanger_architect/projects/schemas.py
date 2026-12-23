from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

ProjectStatus = Literal["active", "paused", "completed"]
TaskStatus = Literal["todo", "in_progress", "done"]
TaskPriority = Literal["low", "normal", "high"]


def _require_timezone(value: datetime | None) -> datetime | None:
    if value is not None and (value.tzinfo is None or value.utcoffset() is None):
        raise ValueError("Schedule timestamps must include a timezone")
    return value


class ProjectCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=10_000)
    location: str | None = Field(default=None, max_length=160)
    building_type: str | None = Field(default=None, max_length=80)
    parent_project_id: UUID | None = None
    start_at: datetime | None = None
    due_at: datetime | None = None

    @field_validator("start_at", "due_at")
    @classmethod
    def validate_timezone(cls, value: datetime | None) -> datetime | None:
        return _require_timezone(value)

    @model_validator(mode="after")
    def validate_schedule(self) -> "ProjectCreate":
        if self.start_at and self.due_at and self.due_at < self.start_at:
            raise ValueError("Project due date must not be before its start date")
        return self


class ProjectUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str | None = Field(default=None, min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=10_000)
    location: str | None = Field(default=None, max_length=160)
    building_type: str | None = Field(default=None, max_length=80)
    status: ProjectStatus | None = None
    start_at: datetime | None = None
    due_at: datetime | None = None

    @field_validator("start_at", "due_at")
    @classmethod
    def validate_timezone(cls, value: datetime | None) -> datetime | None:
        return _require_timezone(value)

    @model_validator(mode="after")
    def validate_schedule(self) -> "ProjectUpdate":
        if self.start_at and self.due_at and self.due_at < self.start_at:
            raise ValueError("Project due date must not be before its start date")
        return self


class ProjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    parent_project_id: UUID | None
    name: str
    description: str | None
    location: str | None
    building_type: str | None
    status: str
    start_at: datetime | None
    due_at: datetime | None
    archived_at: datetime | None
    created_at: datetime
    updated_at: datetime


class ProjectListOut(BaseModel):
    items: list[ProjectOut]
    limit: int
    offset: int


class NoteCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=1, max_length=160)
    body: str = Field(min_length=1, max_length=20_000)


class NoteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    project_id: UUID
    title: str
    body: str
    created_at: datetime
    updated_at: datetime


class TaskCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=10_000)
    status: TaskStatus = "todo"
    priority: TaskPriority = "normal"
    start_at: datetime | None = None
    due_at: datetime | None = None
    estimated_hours: float | None = Field(default=None, ge=0, le=100_000)

    @field_validator("start_at", "due_at")
    @classmethod
    def validate_timezone(cls, value: datetime | None) -> datetime | None:
        return _require_timezone(value)

    @model_validator(mode="after")
    def validate_schedule(self) -> "TaskCreate":
        if self.start_at and self.due_at and self.due_at < self.start_at:
            raise ValueError("Task due date must not be before its start date")
        return self


class TaskUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=10_000)
    status: TaskStatus | None = None
    priority: TaskPriority | None = None
    start_at: datetime | None = None
    due_at: datetime | None = None
    estimated_hours: float | None = Field(default=None, ge=0, le=100_000)
    actual_hours: float | None = Field(default=None, ge=0, le=100_000)

    @field_validator("start_at", "due_at")
    @classmethod
    def validate_timezone(cls, value: datetime | None) -> datetime | None:
        return _require_timezone(value)

    @model_validator(mode="after")
    def validate_schedule(self) -> "TaskUpdate":
        if self.start_at and self.due_at and self.due_at < self.start_at:
            raise ValueError("Task due date must not be before its start date")
        return self


class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    project_id: UUID
    title: str
    description: str | None
    status: str
    priority: str
    start_at: datetime | None
    due_at: datetime | None
    estimated_hours: float | None
    actual_hours: float | None
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime


class ProjectDashboardOut(BaseModel):
    total_projects: int
    active_projects: int
    paused_projects: int
    completed_projects: int
    archived_projects: int
    total_tasks: int
    todo_tasks: int
    in_progress_tasks: int
    done_tasks: int
    overdue_tasks: int
    completion_percent: float
    upcoming_tasks: list[TaskOut]


class ProjectReportOut(BaseModel):
    project: ProjectOut
    total_tasks: int
    todo_tasks: int
    in_progress_tasks: int
    done_tasks: int
    overdue_tasks: int
    completion_percent: float
    estimated_hours: float
    actual_hours: float
    documents_count: int
    notes_count: int
    generated_at: datetime


class ProjectActivityOut(BaseModel):
    id: UUID
    event_type: str
    project_id: UUID
    occurred_at: datetime
