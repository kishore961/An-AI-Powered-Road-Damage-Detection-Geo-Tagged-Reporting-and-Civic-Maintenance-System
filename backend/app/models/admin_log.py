"""AdminLog ORM model matching the `admin_logs` PostgreSQL table."""

from datetime import datetime
from typing import TYPE_CHECKING, Any, Optional

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    String,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.user import User


class AdminLog(Base):
    __tablename__ = "admin_logs"
    __table_args__ = (
        CheckConstraint(
            "entity_type IN ('user', 'road_report', 'damage_detection', 'maintenance_record', 'system')",
            name="chk_admin_logs_entity_type",
        ),
        Index("idx_admin_logs_admin_id", "admin_id"),
        Index("idx_admin_logs_entity", "entity_type", "entity_id"),
        Index("idx_admin_logs_created_at", text("created_at DESC")),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=False), primary_key=True)
    admin_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.id", name="fk_admin_logs_admin", ondelete="RESTRICT"),
        nullable=False,
    )
    action: Mapped[str] = mapped_column(String(80), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(50), nullable=False)
    entity_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    details: Mapped[Optional[dict[str, Any]]] = mapped_column(JSONB, nullable=True)
    ip_address: Mapped[Optional[str]] = mapped_column(String(45), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    # Relationships
    admin: Mapped["User"] = relationship("User", back_populates="admin_logs")
