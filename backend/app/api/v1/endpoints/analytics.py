"""Admin-only analytics and CSV export endpoints (/api/v1/admin/analytics/*)."""

import csv
import io
from typing import Optional

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy import Date, cast, func, select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import require_admin
from app.db.session import get_db
from app.models.admin_log import AdminLog
from app.models.damage_detection import DamageDetection
from app.models.maintenance_record import MaintenanceRecord
from app.models.road_report import RoadReport
from app.models.user import User
from app.schemas.admin import ReportStatus
from app.schemas.analytics import AnalyticsSummaryResponse, DateCountItem, NameCountItem

router = APIRouter(prefix="/admin/analytics", tags=["Analytics & Reports"])


def _csv_safe(value: object) -> str:
    """Neutralize CSV formula injection (Excel/Sheets) for untrusted text fields."""
    text = "" if value is None else str(value)
    if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
        return f"'{text}"
    return text


def _group_to_items(db: Session, column) -> list[NameCountItem]:
    rows = db.execute(select(column, func.count()).group_by(column).order_by(func.count().desc())).all()
    return [NameCountItem(name=str(name), count=int(cnt)) for name, cnt in rows]


@router.get(
    "/summary",
    response_model=AnalyticsSummaryResponse,
    summary="Real PostgreSQL analytics summary (admin only)",
)
def get_analytics_summary(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AnalyticsSummaryResponse:
    total_users = int(db.scalar(select(func.count(User.id))) or 0)
    total_reports = int(db.scalar(select(func.count(RoadReport.id))) or 0)
    resolved_reports = int(
        db.scalar(select(func.count(RoadReport.id)).where(RoadReport.status == "resolved")) or 0
    )
    geo_tagged_reports = int(
        db.scalar(
            select(func.count(RoadReport.id)).where(
                RoadReport.latitude.is_not(None),
                RoadReport.longitude.is_not(None),
            )
        )
        or 0
    )
    total_detections = int(db.scalar(select(func.count(DamageDetection.id))) or 0)
    total_maint = int(db.scalar(select(func.count(MaintenanceRecord.id))) or 0)

    est_sum = db.scalar(select(func.coalesce(func.sum(MaintenanceRecord.estimated_cost), 0)))
    act_sum = db.scalar(select(func.coalesce(func.sum(MaintenanceRecord.actual_cost), 0)))

    day_col = cast(RoadReport.created_at, Date)
    daily_rows = db.execute(
        select(day_col, func.count(RoadReport.id)).group_by(day_col).order_by(day_col.asc())
    ).all()

    res_rate = round((resolved_reports / total_reports) * 100.0, 1) if total_reports > 0 else 0.0
    geo_rate = round((geo_tagged_reports / total_reports) * 100.0, 1) if total_reports > 0 else 0.0

    return AnalyticsSummaryResponse(
        total_users=total_users,
        total_reports=total_reports,
        resolved_reports=resolved_reports,
        resolution_rate_percent=res_rate,
        geo_tagged_reports=geo_tagged_reports,
        geo_tag_rate_percent=geo_rate,
        total_detections=total_detections,
        total_maintenance_records=total_maint,
        total_estimated_cost=round(float(est_sum or 0), 2),
        total_actual_cost=round(float(act_sum or 0), 2),
        reports_by_status=_group_to_items(db, RoadReport.status),
        reports_by_severity=_group_to_items(db, RoadReport.overall_severity),
        reports_by_ai_status=_group_to_items(db, RoadReport.ai_status),
        detections_by_type=_group_to_items(db, DamageDetection.damage_type),
        maintenance_by_status=_group_to_items(db, MaintenanceRecord.status),
        reports_over_time=[DateCountItem(date=str(d), count=int(c)) for d, c in daily_rows],
    )


@router.get(
    "/export/reports.csv",
    summary="Export road reports to CSV (admin only, audited)",
)
def export_reports_csv(
    request: Request,
    status_filter: Optional[ReportStatus] = Query(default=None, alias="status"),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    filters = [RoadReport.status == status_filter] if status_filter is not None else []
    rows = db.scalars(
        select(RoadReport)
        .options(selectinload(RoadReport.reporter), selectinload(RoadReport.detections))
        .where(*filters)
        .order_by(RoadReport.created_at.desc(), RoadReport.id.desc())
    ).all()

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        [
            "Report Code",
            "Title",
            "Reporter Name",
            "Status",
            "Priority",
            "AI Status",
            "Overall Severity",
            "Detections Count",
            "Latitude",
            "Longitude",
            "Location Source",
            "Address",
            "Created At",
        ]
    )
    for r in rows:
        writer.writerow(
            [
                _csv_safe(r.report_code),
                _csv_safe(r.title),
                _csv_safe(r.reporter.full_name if r.reporter else ""),
                _csv_safe(r.status),
                _csv_safe(r.priority),
                _csv_safe(r.ai_status),
                _csv_safe(r.overall_severity),
                len(r.detections),
                "" if r.latitude is None else float(r.latitude),
                "" if r.longitude is None else float(r.longitude),
                _csv_safe(r.location_source),
                _csv_safe(r.location_address or ""),
                r.created_at.isoformat() if r.created_at else "",
            ]
        )

    client_ip = request.client.host if request.client else None
    db.add(
        AdminLog(
            admin_id=admin.id,
            action="EXPORT_REPORTS_CSV",
            entity_type="system",
            entity_id=None,
            details={"row_count": len(rows), "status_filter": status_filter},
            ip_address=client_ip,
        )
    )
    db.commit()

    buffer.seek(0)
    filename = f"roadcare_reports_{status_filter}.csv" if status_filter else "roadcare_reports_all.csv"
    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
