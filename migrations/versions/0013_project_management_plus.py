"""Professional project hierarchy, scheduling and reporting fields.

Revision ID: 0013_project_management_plus
Revises: 0012_ai_plan_limits
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0013_project_management_plus"
down_revision: str | None = "0012_ai_plan_limits"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "projects",
        sa.Column(
            "parent_project_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("projects.id", ondelete="CASCADE"),
            nullable=True,
        ),
    )
    op.add_column("projects", sa.Column("start_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("projects", sa.Column("due_at", sa.DateTime(timezone=True), nullable=True))
    op.create_check_constraint(
        "ck_projects_not_own_parent",
        "projects",
        "parent_project_id IS NULL OR parent_project_id != id",
    )
    op.create_check_constraint(
        "ck_projects_schedule_order",
        "projects",
        "start_at IS NULL OR due_at IS NULL OR due_at >= start_at",
    )
    op.create_index("ix_projects_parent", "projects", ["parent_project_id", "updated_at"])

    op.add_column("project_tasks", sa.Column("start_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column(
        "project_tasks",
        sa.Column("estimated_hours", sa.Numeric(8, 2), nullable=True),
    )
    op.add_column(
        "project_tasks",
        sa.Column("actual_hours", sa.Numeric(8, 2), nullable=True),
    )
    op.add_column(
        "project_tasks",
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_check_constraint(
        "ck_project_tasks_estimated_hours_nonnegative",
        "project_tasks",
        "estimated_hours IS NULL OR estimated_hours >= 0",
    )
    op.create_check_constraint(
        "ck_project_tasks_actual_hours_nonnegative",
        "project_tasks",
        "actual_hours IS NULL OR actual_hours >= 0",
    )
    op.create_index(
        "ix_project_tasks_project_schedule",
        "project_tasks",
        ["project_id", "start_at", "due_at"],
    )
    op.create_check_constraint(
        "ck_project_tasks_schedule_order",
        "project_tasks",
        "start_at IS NULL OR due_at IS NULL OR due_at >= start_at",
    )
    op.create_index(
        "ix_audit_events_target_event_created",
        "audit_events",
        ["target_user_id", "event_type", "created_at"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_audit_events_target_event_created", table_name="audit_events"
    )
    op.drop_constraint(
        "ck_project_tasks_schedule_order", "project_tasks", type_="check"
    )
    op.drop_index("ix_project_tasks_project_schedule", table_name="project_tasks")
    op.drop_constraint(
        "ck_project_tasks_actual_hours_nonnegative", "project_tasks", type_="check"
    )
    op.drop_constraint(
        "ck_project_tasks_estimated_hours_nonnegative", "project_tasks", type_="check"
    )
    op.drop_column("project_tasks", "completed_at")
    op.drop_column("project_tasks", "actual_hours")
    op.drop_column("project_tasks", "estimated_hours")
    op.drop_column("project_tasks", "start_at")
    op.drop_index("ix_projects_parent", table_name="projects")
    op.drop_constraint("ck_projects_schedule_order", "projects", type_="check")
    op.drop_constraint("ck_projects_not_own_parent", "projects", type_="check")
    op.drop_column("projects", "due_at")
    op.drop_column("projects", "start_at")
    op.drop_column("projects", "parent_project_id")
