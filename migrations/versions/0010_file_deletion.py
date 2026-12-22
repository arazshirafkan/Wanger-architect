"""Add durable file deletion lifecycle and retry metadata.

Revision ID: 0010_file_deletion
Revises: 0009_stored_files
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0010_file_deletion"
down_revision: str | None = "0009_stored_files"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.drop_constraint("stored_files_owner_id_fkey", "stored_files", type_="foreignkey")\n    op.alter_column("stored_files", "owner_id", nullable=True)\n    op.create_foreign_key(\n        "fk_stored_files_owner_id_users", "stored_files", "users", ["owner_id"], ["id"],\n        ondelete="SET NULL",\n    )\n    op.add_column("stored_files", sa.Column("status", sa.String(24), nullable=False, server_default="active"))
    op.add_column("stored_files", sa.Column("deletion_attempts", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("stored_files", sa.Column("deletion_requested_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("stored_files", sa.Column("next_deletion_attempt_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("stored_files", sa.Column("deletion_last_error", sa.String(100), nullable=True))
    op.add_column("stored_files", sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True))
    op.create_check_constraint(
        "ck_stored_files_status",
        "stored_files",
        "status IN ('active', 'pending_deletion', 'deletion_failed', 'deleted')",
    )
    op.create_index(
        "ix_stored_files_pending_deletion",
        "stored_files",
        ["next_deletion_attempt_at", "created_at"],
        postgresql_where=sa.text("status = 'pending_deletion'"),
    )
    op.drop_constraint("stored_files_project_id_fkey", "stored_files", type_="foreignkey")
    op.create_foreign_key(
        "fk_stored_files_project_id_projects",
        "stored_files",
        "projects",
        ["project_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    op.drop_constraint("fk_stored_files_project_id_projects", "stored_files", type_="foreignkey")
    op.create_foreign_key(
        "stored_files_project_id_fkey", "stored_files", "projects", ["project_id"], ["id"],
        ondelete="CASCADE",
    )
    op.drop_index("ix_stored_files_pending_deletion", table_name="stored_files")
    op.drop_constraint("ck_stored_files_status", "stored_files", type_="check")
    for column in (
        "deleted_at", "deletion_last_error", "next_deletion_attempt_at",
        "deletion_requested_at", "deletion_attempts", "status",
    ):
        op.drop_column("stored_files", column)
