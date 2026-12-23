from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Index, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from wanger_architect.core.base import Base


def utc_now() -> datetime:
    return datetime.now(UTC)


class UserSubscription(Base):
    """One current subscription per Wanger account; provider data is never client supplied."""

    __tablename__ = "user_subscriptions"
    __table_args__ = (
        CheckConstraint(
            "plan_key IN ('free', 'student', 'professional', 'studio')",
            name="ck_user_subscriptions_plan",
        ),
        CheckConstraint(
            "status IN ('free', 'pending', 'active', 'canceled', 'expired')",
            name="ck_user_subscriptions_status",
        ),
        CheckConstraint(
            "provider IN ('none', 'sandbox', 'stripe')",
            name="ck_user_subscriptions_provider",
        ),
        Index("ix_user_subscriptions_status_period", "status", "current_period_end"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False, unique=True,
    )
    plan_key: Mapped[str] = mapped_column(String(24), nullable=False, default="free")
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="free")
    provider: Mapped[str] = mapped_column(String(16), nullable=False, default="none")
    provider_subscription_id: Mapped[str | None] = mapped_column(String(160), nullable=True)
    current_period_start: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    current_period_end: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    cancel_at_period_end: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )
