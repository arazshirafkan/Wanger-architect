"""Add account subscription state for Wanger plan management.

Revision ID: 0015_subscriptions
Revises: 0014_document_center
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0015_subscriptions"
down_revision: str | None = "0014_document_center"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "user_subscriptions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "user_id", postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True,
        ),
        sa.Column("plan_key", sa.String(24), nullable=False, server_default="free"),
        sa.Column("status", sa.String(16), nullable=False, server_default="free"),
        sa.Column("provider", sa.String(16), nullable=False, server_default="none"),
        sa.Column("provider_subscription_id", sa.String(160), nullable=True),
        sa.Column("current_period_start", sa.DateTime(timezone=True), nullable=True),
        sa.Column("current_period_end", sa.DateTime(timezone=True), nullable=True),
        sa.Column("cancel_at_period_end", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "plan_key IN ('free', 'student', 'professional', 'studio')",
            name="ck_user_subscriptions_plan",
        ),
        sa.CheckConstraint(
            "status IN ('free', 'pending', 'active', 'canceled', 'expired')",
            name="ck_user_subscriptions_status",
        ),
        sa.CheckConstraint(
            "provider IN ('none', 'sandbox', 'stripe')",
            name="ck_user_subscriptions_provider",
        ),
    )
    op.create_index(
        "ix_user_subscriptions_status_period", "user_subscriptions",
        ["status", "current_period_end"],
    )


def downgrade() -> None:
    op.drop_index("ix_user_subscriptions_status_period", table_name="user_subscriptions")
    op.drop_table("user_subscriptions")
