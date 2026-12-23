"""Track reserved AI tokens for plan-level token quotas.

Revision ID: 0012_ai_plan_limits
Revises: 0011_calculation_history
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0012_ai_plan_limits"
down_revision: str | None = "0011_calculation_history"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "ai_usage_reservations",
        sa.Column(
            "provider_id", sa.String(length=40),
            server_default="openai_compatible", nullable=False,
        ),
    )
    op.add_column(
        "ai_usage_reservations",
        sa.Column("model_id", sa.String(length=120), server_default="", nullable=False),
    )
    op.alter_column("ai_usage_reservations", "provider_id", server_default=None)
    op.alter_column("ai_usage_reservations", "model_id", server_default=None)
    op.add_column(
        "ai_usage_reservations",
        sa.Column("reserved_tokens", sa.Integer(), server_default="0", nullable=False),
    )
    op.alter_column("ai_usage_reservations", "reserved_tokens", server_default=None)
    op.create_check_constraint(
        "ck_ai_usage_reserved_tokens_nonnegative", "ai_usage_reservations", "reserved_tokens >= 0"
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_ai_usage_reserved_tokens_nonnegative", "ai_usage_reservations", type_="check"
    )
    op.drop_column("ai_usage_reservations", "model_id")
    op.drop_column("ai_usage_reservations", "provider_id")
    op.drop_column("ai_usage_reservations", "reserved_tokens")
