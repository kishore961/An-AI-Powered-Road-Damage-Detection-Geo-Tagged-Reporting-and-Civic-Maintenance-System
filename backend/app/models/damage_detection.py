"""DamageDetection ORM model matching the `damage_detections` PostgreSQL table."""

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Any, Optional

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
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.road_report import RoadReport


class DamageDetection(Base):
    __tablename__ = "damage_detections"
    __table_args__ = (
        CheckConstraint("confidence_score >= 0 AND confidence_score <= 1", name="chk_damage_detections_confidence"),
        CheckConstraint(
            "severity IN ('low', 'medium', 'high', 'critical', 'unknown')",
            name="chk_damage_detections_severity",
        ),
        CheckConstraint(
            "severity_score IS NULL OR (severity_score >= 0 AND severity_score <= 100)",
            name="chk_damage_detections_severity_score",
        ),
        CheckConstraint("bbox_x1 >= 0 AND bbox_x2 >= bbox_x1", name="chk_damage_detections_bbox_x"),
        CheckConstraint("bbox_y1 >= 0 AND bbox_y2 >= bbox_y1", name="chk_damage_detections_bbox_y"),
        CheckConstraint(
            "(image_width IS NULL OR image_width > 0) AND (image_height IS NULL OR image_height > 0)",
            name="chk_damage_detections_dims",
        ),
        CheckConstraint(
            "box_area_ratio IS NULL OR (box_area_ratio >= 0 AND box_area_ratio <= 1)",
            name="chk_damage_detections_box_area_ratio",
        ),
        Index("idx_damage_detections_report_id", "report_id"),
        Index("idx_damage_detections_damage_type", "damage_type"),
        Index("idx_damage_detections_severity", "severity"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=False), primary_key=True)
    report_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("road_reports.id", name="fk_damage_detections_report", ondelete="CASCADE"),
        nullable=False,
    )
    damage_type: Mapped[str] = mapped_column(String(60), nullable=False)
    raw_class_name: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    confidence_score: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)

    # Physical severity assessment (kept strictly separate from confidence_score)
    severity: Mapped[str] = mapped_column(String(20), nullable=False, server_default="unknown")
    severity_score: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 2), nullable=True)
    severity_method: Mapped[str] = mapped_column(String(100), nullable=False, server_default="unspecified")

    # Bounding box coordinates in pixels + normalized box area ratio
    bbox_x1: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    bbox_y1: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    bbox_x2: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    bbox_y2: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    image_width: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    image_height: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    box_area_ratio: Mapped[Optional[Decimal]] = mapped_column(Numeric(7, 6), nullable=True)

    # Model traceability
    model_name: Mapped[str] = mapped_column(String(100), nullable=False)
    model_version: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    extra_metadata: Mapped[Optional[dict[str, Any]]] = mapped_column(JSONB, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    # Relationships
    report: Mapped["RoadReport"] = relationship("RoadReport", back_populates="detections")
