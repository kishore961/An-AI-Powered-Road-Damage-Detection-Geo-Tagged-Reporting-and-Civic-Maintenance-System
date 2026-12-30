"""Pydantic schemas for geo-tagged map locations."""

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel

ReportStatusType = Literal[
    "submitted",
    "under_review",
    "verified",
    "in_progress",
    "resolved",
    "rejected",
]


class MapLocationItem(BaseModel):
    """Geo-tagged road report marker returned for OpenStreetMap/Leaflet."""

    id: int
    report_code: str
    title: str
    status: ReportStatusType
    overall_severity: str
    ai_status: str
    latitude: float
    longitude: float
    gps_accuracy_meters: Optional[float] = None
    location_address: Optional[str] = None
    landmark: Optional[str] = None
    location_source: str
    image_url: str
    created_at: datetime
    is_own_report: bool


class MapLocationsResponse(BaseModel):
    """List of real geo-tagged reports scoped by user role."""

    scope: Literal["user", "admin"]
    applied_status_filter: Optional[ReportStatusType] = None
    total_geo_tagged: int
    total_without_coordinates: int
    items: list[MapLocationItem]
