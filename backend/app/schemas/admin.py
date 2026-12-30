"""Pydantic schemas for admin dashboard, user/complaint management, maintenance CRUD, and audit logs."""

from datetime import date, datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

UserRole = Literal["user", "admin"]
ReportStatus = Literal[
    "submitted",
    "under_review",
    "verified",
    "in_progress",
    "resolved",
    "rejected",
]
ReportPriority = Literal["low", "medium", "high", "critical"]
MaintenanceType = Literal[
    "patching",
    "resurfacing",
    "crack_sealing",
    "drainage_fix",
    "temporary_repair",
    "inspection",
    "other",
]
MaintenanceStatus = Literal[
    "scheduled",
    "in_progress",
    "completed",
    "on_hold",
    "cancelled",
]


class AdminUserItem(BaseModel):
    id: int
    full_name: str
    email: str
    phone: Optional[str] = None
    role: str
    is_active: bool
    city: Optional[str] = None
    report_count: int = 0
    last_login_at: Optional[datetime] = None
    created_at: datetime


class AdminUserUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    is_active: Optional[bool] = None
    role: Optional[UserRole] = None


class AdminReportItem(BaseModel):
    id: int
    report_code: str
    title: str
    reporter_name: str
    reporter_email: str
    image_url: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    location_address: Optional[str] = None
    ai_status: str
    overall_severity: str
    status: str
    priority: str
    admin_notes: Optional[str] = None
    verified_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    maintenance_count: int = 0
    created_at: datetime
    updated_at: datetime


class AdminReportUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Optional[ReportStatus] = None
    priority: Optional[ReportPriority] = None
    admin_notes: Optional[str] = Field(default=None, max_length=2000)


class MaintenanceCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    report_id: int = Field(..., gt=0)
    maintenance_type: MaintenanceType
    contractor_name: Optional[str] = Field(default=None, max_length=150)
    description: Optional[str] = Field(default=None, max_length=2000)
    estimated_cost: Optional[float] = Field(default=None, ge=0)
    actual_cost: Optional[float] = Field(default=None, ge=0)
    scheduled_date: Optional[date] = None
    status: MaintenanceStatus = "scheduled"
    completion_notes: Optional[str] = Field(default=None, max_length=2000)


class MaintenanceUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    maintenance_type: Optional[MaintenanceType] = None
    contractor_name: Optional[str] = Field(default=None, max_length=150)
    description: Optional[str] = Field(default=None, max_length=2000)
    estimated_cost: Optional[float] = Field(default=None, ge=0)
    actual_cost: Optional[float] = Field(default=None, ge=0)
    scheduled_date: Optional[date] = None
    status: Optional[MaintenanceStatus] = None
    completion_notes: Optional[str] = Field(default=None, max_length=2000)


class MaintenanceItemResponse(BaseModel):
    id: int
    report_id: int
    report_code: str
    report_title: str
    contractor_name: Optional[str] = None
    maintenance_type: str
    status: str
    description: Optional[str] = None
    estimated_cost: Optional[float] = None
    actual_cost: Optional[float] = None
    scheduled_date: Optional[date] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    completion_notes: Optional[str] = None
    created_by_name: str
    created_at: datetime
    updated_at: datetime


class AdminLogItem(BaseModel):
    id: int
    admin_id: int
    admin_name: str
    action: str
    entity_type: str
    entity_id: Optional[int] = None
    details: Optional[dict] = None
    ip_address: Optional[str] = None
    created_at: datetime


class AdminOverviewResponse(BaseModel):
    total_users: int
    active_users: int
    total_admins: int
    total_reports: int
    reports_by_status: dict[str, int]
    reports_by_severity: dict[str, int]
    reports_by_ai_status: dict[str, int]
    total_maintenance_records: int
    maintenance_by_status: dict[str, int]
    recent_reports: list[AdminReportItem]
    recent_logs: list[AdminLogItem]
