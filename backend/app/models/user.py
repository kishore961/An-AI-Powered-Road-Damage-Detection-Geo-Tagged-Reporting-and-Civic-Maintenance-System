"""User ORM model matching the `users` PostgreSQL table."""

from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    Identity,
    Index,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.admin_log import AdminLog
    from app.models.maintenance_record import MaintenanceRecord
    from app.models.road_report import RoadReport


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        UniqueConstraint("email", name="uq_users_email"),
        CheckConstraint("email = LOWER(email)", name="chk_users_email_lowercase"),
        CheckConstraint("role IN ('user', 'admin')", name="chk_users_role"),
        CheckConstraint("LENGTH(TRIM(full_name)) >= 2", name="chk_users_full_name_not_empty"),
        Index("idx_users_role", "role"),
        Index("idx_users_is_active", "is_active"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=False), primary_key=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False, server_default="user")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
    address: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    city: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    avatar_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    last_login_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    reports: Mapped[List["RoadReport"]] = relationship(
        "RoadReport",
        back_populates="reporter",
        foreign_keys="RoadReport.user_id",
    )
    verified_reports: Mapped[List["RoadReport"]] = relationship(
        "RoadReport",
        back_populates="verifier",
        foreign_keys="RoadReport.verified_by",
    )
    created_maintenance: Mapped[List["MaintenanceRecord"]] = relationship(
        "MaintenanceRecord",
        back_populates="creator",
        foreign_keys="MaintenanceRecord.created_by",
    )
    assigned_maintenance: Mapped[List["MaintenanceRecord"]] = relationship(
        "MaintenanceRecord",
        back_populates="assignee",
        foreign_keys="MaintenanceRecord.assigned_to_user_id",
    )
    admin_logs: Mapped[List["AdminLog"]] = relationship(
        "AdminLog",
        back_populates="admin",
    )
