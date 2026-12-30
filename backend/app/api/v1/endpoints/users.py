"""Self-service user profile and personal dashboard endpoints (/api/v1/users/me/*).

Security guarantees:
  - Every route strictly scopes queries to `current_user.id` from the verified JWT.
  - No endpoint lets a regular user read or modify another user's data.
  - `UserProfileUpdateRequest` uses `extra="forbid"`, rejecting `role`, `email`,
    `is_active`, `id`, and `hashed_password` updates with HTTP 422.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.security import hash_password, verify_password
from app.db.session import get_db
from app.models.road_report import RoadReport
from app.models.user import User
from app.schemas.auth import MessageResponse, UserPublicResponse
from app.schemas.user import (
    PasswordChangeRequest,
    RecentReportSummary,
    ReportStatusBreakdown,
    UserDashboardSummaryResponse,
    UserProfileUpdateRequest,
)

router = APIRouter(prefix="/users", tags=["Users"])

PROFILE_COMPLETION_FIELDS = ("full_name", "email", "phone", "address", "city")
ACTIVE_REPORT_STATUSES = ("submitted", "under_review", "verified", "in_progress")


def _compute_profile_completion(user: User) -> tuple[int, list[str]]:
    missing: list[str] = []
    for field in PROFILE_COMPLETION_FIELDS:
        value = getattr(user, field, None)
        if not value or not str(value).strip():
            missing.append(field)
    filled = len(PROFILE_COMPLETION_FIELDS) - len(missing)
    percent = round((filled / len(PROFILE_COMPLETION_FIELDS)) * 100)
    return percent, missing


@router.get(
    "/me",
    response_model=UserPublicResponse,
    summary="Get signed-in user's profile",
)
def get_my_profile(
    current_user: User = Depends(get_current_user),
) -> UserPublicResponse:
    """Return the authenticated user's own profile."""
    return UserPublicResponse.model_validate(current_user)


@router.put(
    "/me",
    response_model=UserPublicResponse,
    summary="Update allowed profile fields for signed-in user",
)
def update_my_profile(
    payload: UserProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserPublicResponse:
    """Update only safe self-service fields (`full_name`, `phone`, `address`, `city`).

    Protected fields (`role`, `is_active`, `email`, `id`, `hashed_password`)
    cannot be changed and are rejected with HTTP 422.
    """
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        return UserPublicResponse.model_validate(current_user)

    if "full_name" in updates:
        if updates["full_name"] is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Full name cannot be empty.",
            )
        current_user.full_name = updates["full_name"]

    if "phone" in updates:
        current_user.phone = updates["phone"]
    if "address" in updates:
        current_user.address = updates["address"]
    if "city" in updates:
        current_user.city = updates["city"]

    db.commit()
    db.refresh(current_user)
    return UserPublicResponse.model_validate(current_user)


@router.post(
    "/me/change-password",
    response_model=MessageResponse,
    summary="Change signed-in user's password",
)
def change_my_password(
    payload: PasswordChangeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Verify current password and replace it with a new Argon2id hash."""
    if not verify_password(payload.current_password, current_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect.",
        )

    if payload.current_password == payload.new_password:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="New password must be different from your current password.",
        )

    current_user.hashed_password = hash_password(payload.new_password)
    db.commit()
    return MessageResponse(message="Password updated successfully.")


@router.get(
    "/me/dashboard",
    response_model=UserDashboardSummaryResponse,
    summary="Get signed-in user's real dashboard summary",
)
def get_my_dashboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserDashboardSummaryResponse:
    """Aggregate real report counts and recent reports strictly for `current_user.id`."""
    status_rows = db.execute(
        select(RoadReport.status, func.count(RoadReport.id))
        .where(RoadReport.user_id == current_user.id)
        .group_by(RoadReport.status)
    ).all()

    counts = {str(st): int(cnt) for st, cnt in status_rows}
    breakdown = ReportStatusBreakdown(
        submitted=counts.get("submitted", 0),
        under_review=counts.get("under_review", 0),
        verified=counts.get("verified", 0),
        in_progress=counts.get("in_progress", 0),
        resolved=counts.get("resolved", 0),
        rejected=counts.get("rejected", 0),
    )

    total_reports = sum(counts.values())
    active_reports = sum(counts.get(s, 0) for s in ACTIVE_REPORT_STATUSES)
    resolved_reports = breakdown.resolved
    rejected_reports = breakdown.rejected

    recent_rows = db.scalars(
        select(RoadReport)
        .where(RoadReport.user_id == current_user.id)
        .order_by(RoadReport.created_at.desc(), RoadReport.id.desc())
        .limit(5)
    ).all()

    completion_pct, missing_fields = _compute_profile_completion(current_user)

    return UserDashboardSummaryResponse(
        profile=UserPublicResponse.model_validate(current_user),
        total_reports=total_reports,
        active_reports=active_reports,
        resolved_reports=resolved_reports,
        rejected_reports=rejected_reports,
        status_breakdown=breakdown,
        recent_reports=[RecentReportSummary.model_validate(row) for row in recent_rows],
        profile_completion_percent=completion_pct,
        missing_profile_fields=missing_fields,
    )
