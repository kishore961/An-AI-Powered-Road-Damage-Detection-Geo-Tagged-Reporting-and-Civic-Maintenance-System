"""Pydantic schemas for citizen complaint submission, tracking, and details."""

from datetime import date, datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

ReportStatus = Literal[
    "submitted",
    "under_review",
    "verified",
    "in_progress",
    "resolved",
    "rejected",
]


class ReportUpdateRequest(BaseModel):
    """Fields an owner is allowed to edit while a report is still `submitted`.

    `extra="forbid"` prevents tampering with `status`, `ai_status`, `user_id`,
    `overall_severity`, `verified_by`, or any admin-controlled fields.
    """

    model_config = ConfigDict(extra="forbid")

    title: Optional[str] = Field(default=None, min_length=3, max_length=150)
    description: Optional[str] = Field(default=None, max_length=2000)
    location_address: Optional[str] = Field(default=None, max_length=300)
    landmark: Optional[str] = Field(default=None, max_length=150)

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        if len(cleaned) < 3:
            raise ValueError("Title must be at least 3 characters.")
        return cleaned

    @field_validator("description", "location_address", "landmark")
    @classmethod
    def clean_optional(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class SavedDetectionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    damage_type: str
    raw_class_name: Optional[str] = None
    confidence_score: float
    severity: str
    severity_score: Optional[float] = None
    severity_method: str
    bbox_x1: float
    bbox_y1: float
    bbox_x2: float
    bbox_y2: float
    image_width: Optional[int] = None
    image_height: Optional[int] = None
    box_area_ratio: Optional[float] = None
    model_name: str
    created_at: datetime


class MaintenanceTimelineItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    maintenance_type: str
    status: str
    contractor_name: Optional[str] = None
    description: Optional[str] = None
    scheduled_date: Optional[date] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    completion_notes: Optional[str] = None
    estimated_cost: Optional[float] = None
    actual_cost: Optional[float] = None
    created_at: datetime
    updated_at: datetime


class ReportSummaryItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    report_code: str
    title: str
    image_url: str
    storage_provider: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    location_address: Optional[str] = None
    location_source: str
    ai_status: str
    overall_severity: str
    status: str
    priority: str
    detection_count: int = 0
    created_at: datetime
    updated_at: datetime


class MyReportsListResponse(BaseModel):
    total: int
    items: list[ReportSummaryItem]


class ReportDetailResponse(BaseModel):
    id: int
    report_code: str
    user_id: int
    title: str
    description: Optional[str] = None

    image_url: str
    image_public_id: Optional[str] = None
    storage_provider: str
    annotated_image_url: Optional[str] = None
    original_filename: Optional[str] = None
    mime_type: Optional[str] = None
    file_size_bytes: Optional[int] = None
    storage_notice: Optional[str] = None

    latitude: Optional[float] = None
    longitude: Optional[float] = None
    gps_accuracy_meters: Optional[float] = None
    location_address: Optional[str] = None
    landmark: Optional[str] = None
    location_source: str

    ai_status: str
    overall_severity: str
    severity_summary_method: Optional[str] = None
    ai_processed_at: Optional[datetime] = None
    ai_notes: Optional[str] = None

    status: str
    priority: str
    admin_notes: Optional[str] = None
    verified_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None

    created_at: datetime
    updated_at: datetime

    detections: list[SavedDetectionResponse]
    maintenance_timeline: list[MaintenanceTimelineItem]
