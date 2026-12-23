"""Add owner-scoped calculation history.

Revision ID: 0011_calculation_history
Revises: 0010_file_deletion
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0011_calculation_history"
down_revision: str | None = "0010_file_deletion"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "calculation_records",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "owner_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "project_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("projects.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("tool", sa.String(80), nullable=False),
        sa.Column("title", sa.String(160), nullable=False),
        sa.Column("engine_version", sa.String(24), nullable=False),
        sa.Column("inputs_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("result_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_calculation_records_owner_created",
        "calculation_records",
        ["owner_id", "created_at"],
    )
    op.create_index(
        "ix_calculation_records_project_created",
        "calculation_records",
        ["project_id", "created_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_calculation_records_project_created", table_name="calculation_records")
    op.drop_index("ix_calculation_records_owner_created", table_name="calculation_records")
    op.drop_table("calculation_records")
