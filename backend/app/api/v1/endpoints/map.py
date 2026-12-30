"""Geo-tagged map locations API (/api/v1/map/locations).

Guarantees:
  - Returns ONLY real road_reports rows that have non-null latitude & longitude.
  - Never invents, substitutes, or defaults missing GPS coordinates.
  - Citizens (`role='user'`) see only their own geo-tagged reports.
  - Administrators (`role='admin'`) see all citizens' geo-tagged reports.
"""

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.road_report import RoadReport
from app.models.user import User
from app.schemas.map import MapLocationItem, MapLocationsResponse, ReportStatusType

router = APIRouter(prefix="/map", tags=["Map & GPS"])


@router.get(
    "/locations",
    response_model=MapLocationsResponse,
    summary="List real geo-tagged road reports for OpenStreetMap",
)
def list_map_locations(
    status_filter: Optional[ReportStatusType] = Query(
        default=None,
        alias="status",
        description="Optional complaint status filter",
    ),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MapLocationsResponse:
    """Return real geo-tagged reports scoped by authenticated user role."""
    is_admin = current_user.role == "admin"

    base_filters = []
    if not is_admin:
        base_filters.append(RoadReport.user_id == current_user.id)
    if status_filter is not None:
        base_filters.append(RoadReport.status == status_filter)

    geo_query = (
        select(RoadReport)
        .where(
            *base_filters,
            RoadReport.latitude.is_not(None),
            RoadReport.longitude.is_not(None),
        )
        .order_by(RoadReport.created_at.desc(), RoadReport.id.desc())
    )
    rows = db.scalars(geo_query).all()

    without_coords_query = select(func.count(RoadReport.id)).where(
        *base_filters,
        RoadReport.latitude.is_(None),
    )
    total_without_coords = int(db.scalar(without_coords_query) or 0)

    items = [
        MapLocationItem(
            id=row.id,
            report_code=row.report_code,
            title=row.title,
            status=row.status,
            overall_severity=row.overall_severity,
            ai_status=row.ai_status,
            latitude=float(row.latitude),
            longitude=float(row.longitude),
            gps_accuracy_meters=(
                float(row.gps_accuracy_meters) if row.gps_accuracy_meters is not None else None
            ),
            location_address=row.location_address,
            landmark=row.landmark,
            location_source=row.location_source,
            image_url=row.image_url,
            created_at=row.created_at,
            is_own_report=(row.user_id == current_user.id),
        )
        for row in rows
    ]

    return MapLocationsResponse(
        scope="admin" if is_admin else "user",
        applied_status_filter=status_filter,
        total_geo_tagged=len(items),
        total_without_coordinates=total_without_coords,
        items=items,
    )
