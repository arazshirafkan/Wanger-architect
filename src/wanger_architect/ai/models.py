from __future__ import annotations

import uuid
from datetime import UTC, date, datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Index, Integer, Numeric, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from wanger_architect.core.base import Base


class AIUsageReservation(Base):
    __tablename__ = "ai_usage_reservations"
    __table_args__ = (
        CheckConstraint("reserved_cost_usd >= 0", name="ck_ai_usage_reserved_nonnegative"),
        CheckConstraint(
            "actual_cost_usd IS NULL OR actual_cost_usd >= 0",
            name="ck_ai_usage_actual_nonnegative",
        ),
        CheckConstraint(
            "status IN ('reserved', 'completed', 'unknown')",
            name="ck_ai_usage_status",
        ),
        Index("ix_ai_usage_period_status", "period_start", "status"),
        Index("ix_ai_usage_user_period", "user_id", "period_start", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    period_start: Mapped[date] = mapped_column(Date, nullable=False)
    reserved_cost_usd: Mapped[Decimal] = mapped_column(Numeric(14, 8), nullable=False)
    input_price_per_million: Mapped[Decimal] = mapped_column(Numeric(14, 8), nullable=False)
    output_price_per_million: Mapped[Decimal] = mapped_column(Numeric(14, 8), nullable=False)
    actual_cost_usd: Mapped[Decimal | None] = mapped_column(Numeric(14, 8), nullable=True)
    input_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    output_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
