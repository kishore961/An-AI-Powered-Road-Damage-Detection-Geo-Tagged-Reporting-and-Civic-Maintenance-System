"""Pydantic schemas for user profile management and personal dashboard."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.auth import UserPublicResponse


def _normalize_optional_text(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


class UserProfileUpdateRequest(BaseModel):
    """Allowed self-service profile fields.

    `extra="forbid"` explicitly rejects attempts to modify protected fields
    such as `role`, `is_active`, `email`, `id`, or `hashed_password`.
    """

    model_config = ConfigDict(extra="forbid")

    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    phone: Optional[str] = Field(default=None, max_length=20)
    address: Optional[str] = Field(default=None, max_length=255)
    city: Optional[str] = Field(default=None, max_length=100)

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Full name must be at least 2 characters.")
        return cleaned

    @field_validator("phone", "address", "city")
    @classmethod
    def strip_optional_fields(cls, value: Optional[str]) -> Optional[str]:
        return _normalize_optional_text(value)


class PasswordChangeRequest(BaseModel):
    """Payload for changing the signed-in user's own password."""

    model_config = ConfigDict(extra="forbid")

    current_password: str = Field(..., min_length=1, max_length=128)
    new_password: str = Field(..., min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, value: str) -> str:
        if not any(ch.isalpha() for ch in value) or not any(ch.isdigit() for ch in value):
            raise ValueError("New password must include at least one letter and one number.")
        return value


class ReportStatusBreakdown(BaseModel):
    """Real count of the signed-in user's reports grouped by status."""

    submitted: int = 0
    under_review: int = 0
    verified: int = 0
    in_progress: int = 0
    resolved: int = 0
    rejected: int = 0


class RecentReportSummary(BaseModel):
    """Lightweight view of a road report belonging to the signed-in user."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    report_code: str
    title: str
    status: str
    overall_severity: str
    ai_status: str
    location_address: Optional[str] = None
    created_at: datetime


class UserDashboardSummaryResponse(BaseModel):
    """Real PostgreSQL-backed summary for the signed-in user's dashboard."""

    profile: UserPublicResponse
    total_reports: int
    active_reports: int
    resolved_reports: int
    rejected_reports: int
    status_breakdown: ReportStatusBreakdown
    recent_reports: list[RecentReportSummary]
    profile_completion_percent: int
    missing_profile_fields: list[str]
