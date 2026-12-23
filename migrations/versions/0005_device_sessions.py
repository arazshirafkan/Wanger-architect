"""Bind access sessions to refresh-token families for device management.

Revision ID: 0005_device_sessions
Revises: 0004_audit_immutability
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0005_device_sessions"
down_revision: str | None = "0004_audit_immutability"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "user_sessions",
        sa.Column("family_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    # Existing access sessions cannot be safely mapped to a refresh family.
    # Revoke them rather than guessing which device they belong to.
    op.execute(
        sa.text(
            "UPDATE user_sessions SET family_id = gen_random_uuid(), "
            "revoked_at = COALESCE(revoked_at, now())"
        )
    )
    op.alter_column("user_sessions", "family_id", nullable=False)
    op.create_index("ix_user_sessions_family_id", "user_sessions", ["family_id"])


def downgrade() -> None:
    op.drop_index("ix_user_sessions_family_id", table_name="user_sessions")
    op.drop_column("user_sessions", "family_id")
