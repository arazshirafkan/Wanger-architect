"""Document center: searchable text, OCR metadata and immutable file versions.

Revision ID: 0014_document_center
Revises: 0013_project_management_plus
"""
import uuid
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0014_document_center"
down_revision: str | None = "0013_project_management_plus"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "document_groups",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("owner_id", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("project_id", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("projects.id", ondelete="SET NULL"), nullable=True),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_document_groups_owner_updated", "document_groups", ["owner_id", "updated_at"]
    )
    op.create_index(
        "ix_document_groups_project_updated", "document_groups", ["project_id", "updated_at"]
    )

    op.add_column(
        "stored_files",
        sa.Column("document_group_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.add_column(
        "stored_files",
        sa.Column("version_number", sa.Integer(), nullable=False, server_default="1"),
    )
    op.add_column(
        "stored_files",
        sa.Column("extraction_status", sa.String(24), nullable=False, server_default="pending"),
    )
    op.add_column("stored_files", sa.Column("extracted_text", sa.Text(), nullable=True))
    op.add_column("stored_files", sa.Column("extraction_error", sa.String(100), nullable=True))
    op.add_column(
        "stored_files", sa.Column("extracted_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.add_column("stored_files", sa.Column("page_count", sa.Integer(), nullable=True))
    op.add_column(
        "stored_files",
        sa.Column(
            "metadata_json", postgresql.JSONB(astext_type=sa.Text()),
            nullable=False, server_default=sa.text("'{}'::jsonb"),
        ),
    )

    connection = op.get_bind()
    rows = connection.execute(sa.text(
        "SELECT id, owner_id, project_id, original_name, created_at "
        "FROM stored_files WHERE owner_id IS NOT NULL"
    )).mappings().all()
    for row in rows:
        group_id = uuid.uuid4()
        created_at = row["created_at"]
        connection.execute(
            sa.text(
                "INSERT INTO document_groups "
                "(id, owner_id, project_id, title, created_at, updated_at) "
                "VALUES (:id, :owner_id, :project_id, :title, :created_at, :updated_at)"
            ),
            {
                "id": group_id, "owner_id": row["owner_id"], "project_id": row["project_id"],
                "title": row["original_name"], "created_at": created_at, "updated_at": created_at,
            },
        )
        connection.execute(
            sa.text("UPDATE stored_files SET document_group_id = :group_id WHERE id = :file_id"),
            {"group_id": group_id, "file_id": row["id"]},
        )

    op.create_foreign_key(
        "fk_stored_files_document_group_id_document_groups",
        "stored_files", "document_groups", ["document_group_id"], ["id"], ondelete="SET NULL",
    )
    op.create_check_constraint(
        "ck_stored_files_version_number", "stored_files", "version_number >= 1"
    )
    op.create_check_constraint(
        "ck_stored_files_extraction_status", "stored_files",
        "extraction_status IN ('pending', 'extracted', 'ocr_unavailable', 'failed')",
    )
    op.create_index(
        "ix_stored_files_document_version", "stored_files",
        ["document_group_id", "version_number"],
    )
    op.create_index("ix_stored_files_owner_status", "stored_files", ["owner_id", "status"])


def downgrade() -> None:
    op.drop_index("ix_stored_files_owner_status", table_name="stored_files")
    op.drop_index("ix_stored_files_document_version", table_name="stored_files")
    op.drop_constraint("ck_stored_files_extraction_status", "stored_files", type_="check")
    op.drop_constraint("ck_stored_files_version_number", "stored_files", type_="check")
    op.drop_constraint(
        "fk_stored_files_document_group_id_document_groups", "stored_files", type_="foreignkey"
    )
    for column in (
        "metadata_json", "page_count", "extracted_at", "extraction_error",
        "extracted_text", "extraction_status", "version_number", "document_group_id",
    ):
        op.drop_column("stored_files", column)
    op.drop_index("ix_document_groups_project_updated", table_name="document_groups")
    op.drop_index("ix_document_groups_owner_updated", table_name="document_groups")
    op.drop_table("document_groups")
