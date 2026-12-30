"""MaintenanceRecord ORM model matching the `maintenance_records` PostgreSQL table."""

from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Optional

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.road_report import RoadReport
    from app.models.user import User


class MaintenanceRecord(Base):
    __tablename__ = "maintenance_records"
    __table_args__ = (
        CheckConstraint(
            "maintenance_type IN ("
            "'patching', 'resurfacing', 'crack_sealing', 'drainage_fix', "
            "'temporary_repair', 'inspection', 'other')",
            name="chk_maintenance_type",
        ),
        CheckConstraint(
            "status IN ('scheduled', 'in_progress', 'completed', 'on_hold', 'cancelled')",
            name="chk_maintenance_status",
        ),
        CheckConstraint("estimated_cost IS NULL OR estimated_cost >= 0", name="chk_maintenance_estimated_cost"),
        CheckConstraint("actual_cost IS NULL OR actual_cost >= 0", name="chk_maintenance_actual_cost"),
        Index("idx_maintenance_report_id", "report_id"),
        Index("idx_maintenance_status", "status"),
        Index("idx_maintenance_scheduled_date", "scheduled_date"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=False), primary_key=True)
    report_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("road_reports.id", name="fk_maintenance_report", ondelete="CASCADE"),
        nullable=False,
    )
    assigned_to_user_id: Mapped[Optional[int]] = mapped_column(
        BigInteger,
        ForeignKey("users.id", name="fk_maintenance_assigned_to", ondelete="SET NULL"),
        nullable=True,
    )
    created_by: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.id", name="fk_maintenance_created_by", ondelete="RESTRICT"),
        nullable=False,
    )
    contractor_name: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    maintenance_type: Mapped[str] = mapped_column(String(50), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, server_default="scheduled")
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    estimated_cost: Mapped[Optional[Decimal]] = mapped_column(Numeric(12, 2), nullable=True)
    actual_cost: Mapped[Optional[Decimal]] = mapped_column(Numeric(12, 2), nullable=True)
    scheduled_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completion_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    before_photo_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    after_photo_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    report: Mapped["RoadReport"] = relationship("RoadReport", back_populates="maintenance_records")
    assignee: Mapped[Optional["User"]] = relationship(
        "User", back_populates="assigned_maintenance", foreign_keys=[assigned_to_user_id]
    )
    creator: Mapped["User"] = relationship(
        "User", back_populates="created_maintenance", foreign_keys=[created_by]
    )
