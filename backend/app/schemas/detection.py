"""Pydantic schemas for AI detection status, inference results, and admin monitoring."""

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel


class AIStatusResponse(BaseModel):
    """Live model availability, OpenCV status, and documented severity methodology."""

    model_status: str  # "ready" | "missing_weights" | "missing_dependency"
    weights_path: str
    weights_exists: bool
    ultralytics_installed: bool
    opencv_available: bool
    opencv_version: Optional[str] = None
    confidence_threshold: float
    message: str
    severity_methodology: dict[str, Any]


class DetectionBoxResponse(BaseModel):
    """Single detected road defect (confidence kept separate from physical severity)."""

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
    image_width: int
    image_height: int
    box_area_ratio: float


class DetectionRunResponse(BaseModel):
    """Response returned after OpenCV preprocessing and YOLOv8 check/inference."""

    ai_status: str  # "completed" | "no_damage_found" | "missing_weights" | "missing_dependency" | "failed"
    model_name: str
    model_version: Optional[str] = None
    overall_severity: str
    severity_method: str
    ai_notes: str
    original_image_url: str
    original_storage_provider: str
    annotated_image_url: Optional[str] = None
    storage_notice: Optional[str] = None
    preprocessing: dict[str, Any]
    detections: list[DetectionBoxResponse]
    report_id: Optional[int] = None
    processed_at: datetime


class AdminAIRecentReport(BaseModel):
    id: int
    report_code: str
    title: str
    ai_status: str
    overall_severity: str
    ai_processed_at: Optional[datetime] = None
    ai_notes: Optional[str] = None


class AdminAIMonitoringResponse(BaseModel):
    """Real PostgreSQL-backed monitoring snapshot for administrators."""

    model_status: AIStatusResponse
    total_reports: int
    reports_by_ai_status: dict[str, int]
    total_detections: int
    detections_by_type: dict[str, int]
    detections_by_severity: dict[str, int]
    avg_confidence_score: Optional[float] = None
    recent_reports: list[AdminAIRecentReport]
