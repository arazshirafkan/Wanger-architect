"""Add durable AI usage reservations and monthly spend accounting.

Revision ID: 0006_ai_usage
Revises: 0005_device_sessions
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0006_ai_usage"
down_revision: str | None = "0005_device_sessions"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "ai_usage_reservations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("period_start", sa.Date(), nullable=False),
        sa.Column("reserved_cost_usd", sa.Numeric(14, 8), nullable=False),
        sa.Column("input_price_per_million", sa.Numeric(14, 8), nullable=False),
        sa.Column("output_price_per_million", sa.Numeric(14, 8), nullable=False),
        sa.Column("actual_cost_usd", sa.Numeric(14, 8), nullable=True),
        sa.Column("input_tokens", sa.Integer(), nullable=True),
        sa.Column("output_tokens", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("reserved_cost_usd >= 0", name="ck_ai_usage_reserved_nonnegative"),
        sa.CheckConstraint(
            "actual_cost_usd IS NULL OR actual_cost_usd >= 0",
            name="ck_ai_usage_actual_nonnegative",
        ),
        sa.CheckConstraint(
            "status IN ('reserved', 'completed', 'unknown')",
            name="ck_ai_usage_status",
        ),
    )
    op.create_index(
        "ix_ai_usage_period_status", "ai_usage_reservations", ["period_start", "status"]
    )
    op.create_index(
        "ix_ai_usage_user_period",
        "ai_usage_reservations",
        ["user_id", "period_start", "status"],
    )


def downgrade() -> None:
    op.drop_index("ix_ai_usage_user_period", table_name="ai_usage_reservations")
    op.drop_index("ix_ai_usage_period_status", table_name="ai_usage_reservations")
    op.drop_table("ai_usage_reservations")
