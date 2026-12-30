"""RoadReport ORM model matching the `road_reports` PostgreSQL table."""

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.damage_detection import DamageDetection
    from app.models.maintenance_record import MaintenanceRecord
    from app.models.user import User


class RoadReport(Base):
    __tablename__ = "road_reports"
    __table_args__ = (
        UniqueConstraint("report_code", name="uq_road_reports_code"),
        CheckConstraint("storage_provider IN ('cloudinary', 'local')", name="chk_road_reports_storage_provider"),
        CheckConstraint("file_size_bytes IS NULL OR file_size_bytes > 0", name="chk_road_reports_file_size"),
        CheckConstraint("latitude IS NULL OR (latitude >= -90 AND latitude <= 90)", name="chk_road_reports_lat_range"),
        CheckConstraint("longitude IS NULL OR (longitude >= -180 AND longitude <= 180)", name="chk_road_reports_lng_range"),
        CheckConstraint("(latitude IS NULL) = (longitude IS NULL)", name="chk_road_reports_lat_lng_pair"),
        CheckConstraint("gps_accuracy_meters IS NULL OR gps_accuracy_meters >= 0", name="chk_road_reports_gps_accuracy"),
        CheckConstraint("location_source IN ('gps', 'manual', 'unavailable')", name="chk_road_reports_location_source"),
        CheckConstraint(
            "ai_status IN ('pending', 'completed', 'no_damage_found', 'missing_weights', 'failed')",
            name="chk_road_reports_ai_status",
        ),
        CheckConstraint(
            "overall_severity IN ('low', 'medium', 'high', 'critical', 'unknown')",
            name="chk_road_reports_overall_severity",
        ),
        CheckConstraint(
            "status IN ('submitted', 'under_review', 'verified', 'in_progress', 'resolved', 'rejected')",
            name="chk_road_reports_status",
        ),
        CheckConstraint(
            "priority IN ('low', 'medium', 'high', 'critical')",
            name="chk_road_reports_priority",
        ),
        Index("idx_road_reports_user_id", "user_id"),
        Index("idx_road_reports_status", "status"),
        Index("idx_road_reports_ai_status", "ai_status"),
        Index("idx_road_reports_overall_severity", "overall_severity"),
        Index("idx_road_reports_created_at", text("created_at DESC")),
        Index(
            "idx_road_reports_coords",
            "latitude",
            "longitude",
            postgresql_where=text("latitude IS NOT NULL AND longitude IS NOT NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=False), primary_key=True)
    report_code: Mapped[str] = mapped_column(String(32), nullable=False)
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", name="fk_road_reports_user", ondelete="RESTRICT"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Original & annotated image storage
    image_url: Mapped[str] = mapped_column(Text, nullable=False)
    image_public_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    storage_provider: Mapped[str] = mapped_column(String(20), nullable=False, server_default="local")
    annotated_image_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    annotated_image_public_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    original_filename: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    mime_type: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    file_size_bytes: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # Geo-tagged location (nullable so missing GPS never creates fake data)
    latitude: Mapped[Optional[Decimal]] = mapped_column(Numeric(9, 6), nullable=True)
    longitude: Mapped[Optional[Decimal]] = mapped_column(Numeric(9, 6), nullable=True)
    gps_accuracy_meters: Mapped[Optional[Decimal]] = mapped_column(Numeric(8, 2), nullable=True)
    location_address: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    landmark: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    location_source: Mapped[str] = mapped_column(String(20), nullable=False, server_default="unavailable")

    # AI processing & physical severity summary
    ai_status: Mapped[str] = mapped_column(String(30), nullable=False, server_default="pending")
    overall_severity: Mapped[str] = mapped_column(String(20), nullable=False, server_default="unknown")
    severity_summary_method: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    ai_processed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    ai_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Complaint workflow
    status: Mapped[str] = mapped_column(String(30), nullable=False, server_default="submitted")
    priority: Mapped[str] = mapped_column(String(20), nullable=False, server_default="medium")
    admin_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    verified_by: Mapped[Optional[int]] = mapped_column(
        BigInteger, ForeignKey("users.id", name="fk_road_reports_verified_by", ondelete="SET NULL"), nullable=True
    )
    verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    reporter: Mapped["User"] = relationship("User", back_populates="reports", foreign_keys=[user_id])
    verifier: Mapped[Optional["User"]] = relationship(
        "User", back_populates="verified_reports", foreign_keys=[verified_by]
    )
    detections: Mapped[List["DamageDetection"]] = relationship(
        "DamageDetection", back_populates="report", cascade="all, delete-orphan"
    )
    maintenance_records: Mapped[List["MaintenanceRecord"]] = relationship(
        "MaintenanceRecord", back_populates="report", cascade="all, delete-orphan"
    )
