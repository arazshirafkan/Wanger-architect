from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, Index, Integer, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from wanger_architect.core.base import Base


def utc_now() -> datetime:
    return datetime.now(UTC)


class StoredFile(Base):
    __tablename__ = "stored_files"
    __table_args__ = (
        UniqueConstraint("storage_key", name="uq_stored_files_storage_key"),
        Index("ix_stored_files_owner_created", "owner_id", "created_at"),
        Index("ix_stored_files_project_created", "project_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    owner_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    project_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=True
    )
    storage_key: Mapped[str] = mapped_column(String(512), nullable=False)
    original_name: Mapped[str] = mapped_column(String(255), nullable=False)
    content_type: Mapped[str] = mapped_column(String(100), nullable=False)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="active", nullable=False)\n    deletion_attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)\n    deletion_requested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)\n    next_deletion_attempt_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)\n    deletion_last_error: Mapped[str | None] = mapped_column(String(100), nullable=True)\n    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)\n    status: Mapped[str] = mapped_column(String(24), default="active", nullable=False)\n    deletion_attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)\n    deletion_requested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)\n    next_deletion_attempt_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)\n    deletion_last_error: Mapped[str | None] = mapped_column(String(100), nullable=True)\n    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)\n    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
