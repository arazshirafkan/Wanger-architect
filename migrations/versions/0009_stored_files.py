"""Add owner-scoped file metadata.

Revision ID: 0009_stored_files
Revises: 0008_projects
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0009_stored_files"
down_revision: str | None = "0008_projects"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "stored_files",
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
            sa.ForeignKey("projects.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column("storage_key", sa.String(512), nullable=False),
        sa.Column("original_name", sa.String(255), nullable=False),
        sa.Column("content_type", sa.String(100), nullable=False),
        sa.Column("size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("sha256", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("storage_key", name="uq_stored_files_storage_key"),
        sa.CheckConstraint(
            "size_bytes > 0 AND size_bytes <= 20971520",
            name="ck_stored_files_size",
        ),
        sa.CheckConstraint(
            "content_type IN ('application/pdf','image/jpeg','image/png','image/webp')",
            name="ck_stored_files_content_type",
        ),
    )
    op.create_index(
        "ix_stored_files_owner_created", "stored_files", ["owner_id", "created_at"]
    )
    op.create_index(
        "ix_stored_files_project_created", "stored_files", ["project_id", "created_at"]
    )


def downgrade() -> None:
    op.drop_index("ix_stored_files_project_created", table_name="stored_files")
    op.drop_index("ix_stored_files_owner_created", table_name="stored_files")
    op.drop_table("stored_files")
