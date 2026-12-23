"""Track reserved AI tokens for plan-level token quotas.

Revision ID: 0011_ai_plan_limits
Revises: 0010_file_deletion
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0011_ai_plan_limits"
down_revision: str | None = "0010_file_deletion"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "ai_usage_reservations",
        sa.Column("reserved_tokens", sa.Integer(), server_default="0", nullable=False),
    )
    op.alter_column("ai_usage_reservations", "reserved_tokens", server_default=None)


def downgrade() -> None:
    op.drop_column("ai_usage_reservations", "reserved_tokens")
