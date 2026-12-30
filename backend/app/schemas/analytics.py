"""Pydantic schemas for admin analytics summary responses."""

from pydantic import BaseModel


class NameCountItem(BaseModel):
    name: str
    count: int


class DateCountItem(BaseModel):
    date: str
    count: int


class AnalyticsSummaryResponse(BaseModel):
    """Real PostgreSQL-backed analytics for municipal administrators."""

    total_users: int
    total_reports: int
    resolved_reports: int
    resolution_rate_percent: float
    geo_tagged_reports: int
    geo_tag_rate_percent: float
    total_detections: int
    total_maintenance_records: int
    total_estimated_cost: float
    total_actual_cost: float
    reports_by_status: list[NameCountItem]
    reports_by_severity: list[NameCountItem]
    reports_by_ai_status: list[NameCountItem]
    detections_by_type: list[NameCountItem]
    maintenance_by_status: list[NameCountItem]
    reports_over_time: list[DateCountItem]
