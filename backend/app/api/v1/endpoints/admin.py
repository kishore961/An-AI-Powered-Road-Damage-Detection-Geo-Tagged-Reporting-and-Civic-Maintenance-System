"""Admin-only management endpoints & immutable audit logging (/api/v1/admin/*)."""

from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import require_admin
from app.db.session import get_db
from app.models.admin_log import AdminLog
from app.models.maintenance_record import MaintenanceRecord
from app.models.road_report import RoadReport
from app.models.user import User
from app.schemas.admin import (
    AdminLogItem,
    AdminOverviewResponse,
    AdminReportItem,
    AdminReportUpdateRequest,
    AdminUserItem,
    AdminUserUpdateRequest,
    MaintenanceCreateRequest,
    MaintenanceItemResponse,
    MaintenanceStatus,
    MaintenanceUpdateRequest,
    ReportStatus,
    UserRole,
)
from app.schemas.auth import MessageResponse

router = APIRouter(prefix="/admin", tags=["Administration"])


def _write_admin_log(
    db: Session,
    *,
    admin: User,
    request: Request,
    action: str,
    entity_type: str,
    entity_id: Optional[int],
    details: dict,
) -> None:
    """Append an immutable audit entry to `admin_logs` (never store secrets)."""
    client_ip = request.client.host if request.client else None
    db.add(
        AdminLog(
            admin_id=admin.id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            details=details,
            ip_address=client_ip,
        )
    )


def _serialize_report_item(report: RoadReport) -> AdminReportItem:
    return AdminReportItem(
        id=report.id,
        report_code=report.report_code,
        title=report.title,
        reporter_name=report.reporter.full_name if report.reporter else "Unknown",
        reporter_email=report.reporter.email if report.reporter else "—",
        image_url=report.image_url,
        latitude=float(report.latitude) if report.latitude is not None else None,
        longitude=float(report.longitude) if report.longitude is not None else None,
        location_address=report.location_address,
        ai_status=report.ai_status,
        overall_severity=report.overall_severity,
        status=report.status,
        priority=report.priority,
        admin_notes=report.admin_notes,
        verified_at=report.verified_at,
        resolved_at=report.resolved_at,
        maintenance_count=len(report.maintenance_records),
        created_at=report.created_at,
        updated_at=report.updated_at,
    )


def _serialize_maintenance(rec: MaintenanceRecord) -> MaintenanceItemResponse:
    return MaintenanceItemResponse(
        id=rec.id,
        report_id=rec.report_id,
        report_code=rec.report.report_code if rec.report else f"#{rec.report_id}",
        report_title=rec.report.title if rec.report else "—",
        contractor_name=rec.contractor_name,
        maintenance_type=rec.maintenance_type,
        status=rec.status,
        description=rec.description,
        estimated_cost=float(rec.estimated_cost) if rec.estimated_cost is not None else None,
        actual_cost=float(rec.actual_cost) if rec.actual_cost is not None else None,
        scheduled_date=rec.scheduled_date,
        started_at=rec.started_at,
        completed_at=rec.completed_at,
        completion_notes=rec.completion_notes,
        created_by_name=rec.creator.full_name if rec.creator else "Admin",
        created_at=rec.created_at,
        updated_at=rec.updated_at,
    )


def _serialize_log(log: AdminLog) -> AdminLogItem:
    return AdminLogItem(
        id=log.id,
        admin_id=log.admin_id,
        admin_name=log.admin.full_name if log.admin else "Admin",
        action=log.action,
        entity_type=log.entity_type,
        entity_id=log.entity_id,
        details=log.details,
        ip_address=log.ip_address,
        created_at=log.created_at,
    )


@router.get("/overview", response_model=AdminOverviewResponse, summary="Admin KPI overview")
def get_admin_overview(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminOverviewResponse:
    total_users = int(db.scalar(select(func.count(User.id))) or 0)
    active_users = int(db.scalar(select(func.count(User.id)).where(User.is_active.is_(True))) or 0)
    total_admins = int(db.scalar(select(func.count(User.id)).where(User.role == "admin")) or 0)
    total_reports = int(db.scalar(select(func.count(RoadReport.id))) or 0)
    total_maint = int(db.scalar(select(func.count(MaintenanceRecord.id))) or 0)

    def _group_counts(col):
        rows = db.execute(select(col, func.count()).group_by(col)).all()
        return {str(k): int(v) for k, v in rows}

    recent_report_rows = db.scalars(
        select(RoadReport)
        .options(selectinload(RoadReport.reporter), selectinload(RoadReport.maintenance_records))
        .order_by(RoadReport.created_at.desc(), RoadReport.id.desc())
        .limit(6)
    ).all()

    recent_log_rows = db.scalars(
        select(AdminLog)
        .options(selectinload(AdminLog.admin))
        .order_by(AdminLog.created_at.desc(), AdminLog.id.desc())
        .limit(10)
    ).all()

    return AdminOverviewResponse(
        total_users=total_users,
        active_users=active_users,
        total_admins=total_admins,
        total_reports=total_reports,
        reports_by_status=_group_counts(RoadReport.status),
        reports_by_severity=_group_counts(RoadReport.overall_severity),
        reports_by_ai_status=_group_counts(RoadReport.ai_status),
        total_maintenance_records=total_maint,
        maintenance_by_status=_group_counts(MaintenanceRecord.status),
        recent_reports=[_serialize_report_item(r) for r in recent_report_rows],
        recent_logs=[_serialize_log(l) for l in recent_log_rows],
    )


# ----------------- User Management -----------------
@router.get("/users", response_model=list[AdminUserItem], summary="List all users (admin only)")
def list_users(
    search: Optional[str] = Query(default=None, max_length=120),
    role: Optional[UserRole] = Query(default=None),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[AdminUserItem]:
    filters = []
    if role is not None:
        filters.append(User.role == role)
    if search and search.strip():
        pat = f"%{search.strip()}%"
        filters.append(or_(User.full_name.ilike(pat), User.email.ilike(pat), User.city.ilike(pat)))

    users = db.scalars(select(User).where(*filters).order_by(User.created_at.desc(), User.id.desc())).all()
    report_counts = dict(
        db.execute(select(RoadReport.user_id, func.count(RoadReport.id)).group_by(RoadReport.user_id)).all()
    )

    return [
        AdminUserItem(
            id=u.id,
            full_name=u.full_name,
            email=u.email,
            phone=u.phone,
            role=u.role,
            is_active=u.is_active,
            city=u.city,
            report_count=int(report_counts.get(u.id, 0)),
            last_login_at=u.last_login_at,
            created_at=u.created_at,
        )
        for u in users
    ]


@router.patch("/users/{user_id}", response_model=AdminUserItem, summary="Update user active state or role")
def update_user_as_admin(
    user_id: int,
    payload: AdminUserUpdateRequest,
    request: Request,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminUserItem:
    target = db.get(User, user_id)
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    updates = payload.model_dump(exclude_unset=True)
    if target.id == admin.id:
        if updates.get("is_active") is False:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Administrators cannot deactivate their own account.",
            )
        if updates.get("role") == "user":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Administrators cannot demote their own role.",
            )

    changes: dict = {}
    if "is_active" in updates and updates["is_active"] is not None:
        changes["is_active"] = {"from": target.is_active, "to": updates["is_active"]}
        target.is_active = updates["is_active"]
    if "role" in updates and updates["role"] is not None:
        changes["role"] = {"from": target.role, "to": updates["role"]}
        target.role = updates["role"]

    if changes:
        _write_admin_log(
            db,
            admin=admin,
            request=request,
            action="UPDATE_USER",
            entity_type="user",
            entity_id=target.id,
            details={"target_email": target.email, "changes": changes},
        )
        db.commit()
        db.refresh(target)

    count = int(db.scalar(select(func.count(RoadReport.id)).where(RoadReport.user_id == target.id)) or 0)
    return AdminUserItem(
        id=target.id,
        full_name=target.full_name,
        email=target.email,
        phone=target.phone,
        role=target.role,
        is_active=target.is_active,
        city=target.city,
        report_count=count,
        last_login_at=target.last_login_at,
        created_at=target.created_at,
    )


# ----------------- Complaint Management -----------------
@router.get("/reports", response_model=list[AdminReportItem], summary="List all road reports (admin only)")
def list_all_reports(
    search: Optional[str] = Query(default=None, max_length=120),
    status_filter: Optional[ReportStatus] = Query(default=None, alias="status"),
    severity: Optional[str] = Query(default=None, max_length=20),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[AdminReportItem]:
    filters = []
    if status_filter is not None:
        filters.append(RoadReport.status == status_filter)
    if severity and severity.strip():
        filters.append(RoadReport.overall_severity == severity.strip().lower())
    if search and search.strip():
        pat = f"%{search.strip()}%"
        filters.append(
            or_(
                RoadReport.report_code.ilike(pat),
                RoadReport.title.ilike(pat),
                RoadReport.location_address.ilike(pat),
            )
        )

    rows = db.scalars(
        select(RoadReport)
        .options(selectinload(RoadReport.reporter), selectinload(RoadReport.maintenance_records))
        .where(*filters)
        .order_by(RoadReport.created_at.desc(), RoadReport.id.desc())
    ).all()
    return [_serialize_report_item(r) for r in rows]


@router.patch("/reports/{report_id}", response_model=AdminReportItem, summary="Verify or update complaint status")
def update_report_as_admin(
    report_id: int,
    payload: AdminReportUpdateRequest,
    request: Request,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminReportItem:
    report = db.scalar(
        select(RoadReport)
        .options(selectinload(RoadReport.reporter), selectinload(RoadReport.maintenance_records))
        .where(RoadReport.id == report_id)
    )
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Road report not found.")

    updates = payload.model_dump(exclude_unset=True)
    changes: dict = {}
    action = "UPDATE_REPORT_STATUS"
    now = datetime.now(timezone.utc)

    if "status" in updates and updates["status"] is not None:
        old_status = report.status
        new_status = updates["status"]
        changes["status"] = {"from": old_status, "to": new_status}
        report.status = new_status
        if new_status == "verified":
            action = "VERIFY_REPORT"
            report.verified_by = admin.id
            report.verified_at = now
        elif new_status in ("in_progress", "resolved") and report.verified_at is None:
            report.verified_by = admin.id
            report.verified_at = now
        if new_status == "resolved":
            report.resolved_at = now

    if "priority" in updates and updates["priority"] is not None:
        changes["priority"] = {"from": report.priority, "to": updates["priority"]}
        report.priority = updates["priority"]

    if "admin_notes" in updates:
        cleaned_notes = updates["admin_notes"].strip() if updates["admin_notes"] else None
        changes["admin_notes_updated"] = True
        report.admin_notes = cleaned_notes

    if changes:
        _write_admin_log(
            db,
            admin=admin,
            request=request,
            action=action,
            entity_type="road_report",
            entity_id=report.id,
            details={"report_code": report.report_code, "changes": changes},
        )
        db.commit()
        db.refresh(report)

    return _serialize_report_item(report)


# ----------------- Maintenance Record CRUD -----------------
@router.get("/maintenance", response_model=list[MaintenanceItemResponse], summary="List maintenance history")
def list_maintenance_records(
    status_filter: Optional[MaintenanceStatus] = Query(default=None, alias="status"),
    report_id: Optional[int] = Query(default=None, gt=0),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[MaintenanceItemResponse]:
    filters = []
    if status_filter is not None:
        filters.append(MaintenanceRecord.status == status_filter)
    if report_id is not None:
        filters.append(MaintenanceRecord.report_id == report_id)

    rows = db.scalars(
        select(MaintenanceRecord)
        .options(selectinload(MaintenanceRecord.report), selectinload(MaintenanceRecord.creator))
        .where(*filters)
        .order_by(MaintenanceRecord.created_at.desc(), MaintenanceRecord.id.desc())
    ).all()
    return [_serialize_maintenance(r) for r in rows]


@router.post(
    "/maintenance",
    response_model=MaintenanceItemResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a maintenance work order",
)
def create_maintenance_record(
    payload: MaintenanceCreateRequest,
    request: Request,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> MaintenanceItemResponse:
    report = db.get(RoadReport, payload.report_id)
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Target road report not found.")

    now = datetime.now(timezone.utc)
    rec = MaintenanceRecord(
        report_id=payload.report_id,
        created_by=admin.id,
        maintenance_type=payload.maintenance_type,
        contractor_name=payload.contractor_name.strip() if payload.contractor_name else None,
        description=payload.description.strip() if payload.description else None,
        estimated_cost=Decimal(f"{payload.estimated_cost:.2f}") if payload.estimated_cost is not None else None,
        actual_cost=Decimal(f"{payload.actual_cost:.2f}") if payload.actual_cost is not None else None,
        scheduled_date=payload.scheduled_date,
        status=payload.status,
        started_at=now if payload.status == "in_progress" else None,
        completed_at=now if payload.status == "completed" else None,
        completion_notes=payload.completion_notes.strip() if payload.completion_notes else None,
    )
    db.add(rec)
    db.flush()

    _write_admin_log(
        db,
        admin=admin,
        request=request,
        action="CREATE_MAINTENANCE",
        entity_type="maintenance_record",
        entity_id=rec.id,
        details={
            "report_id": report.id,
            "report_code": report.report_code,
            "maintenance_type": rec.maintenance_type,
            "status": rec.status,
        },
    )
    db.commit()

    loaded = db.scalar(
        select(MaintenanceRecord)
        .options(selectinload(MaintenanceRecord.report), selectinload(MaintenanceRecord.creator))
        .where(MaintenanceRecord.id == rec.id)
    )
    return _serialize_maintenance(loaded)


@router.patch(
    "/maintenance/{record_id}",
    response_model=MaintenanceItemResponse,
    summary="Update a maintenance record",
)
def update_maintenance_record(
    record_id: int,
    payload: MaintenanceUpdateRequest,
    request: Request,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> MaintenanceItemResponse:
    rec = db.scalar(
        select(MaintenanceRecord)
        .options(selectinload(MaintenanceRecord.report), selectinload(MaintenanceRecord.creator))
        .where(MaintenanceRecord.id == record_id)
    )
    if rec is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Maintenance record not found.")

    updates = payload.model_dump(exclude_unset=True)
    now = datetime.now(timezone.utc)
    changes: dict = {}

    if "maintenance_type" in updates and updates["maintenance_type"] is not None:
        changes["maintenance_type"] = updates["maintenance_type"]
        rec.maintenance_type = updates["maintenance_type"]
    if "contractor_name" in updates:
        rec.contractor_name = updates["contractor_name"].strip() if updates["contractor_name"] else None
        changes["contractor_name"] = rec.contractor_name
    if "description" in updates:
        rec.description = updates["description"].strip() if updates["description"] else None
        changes["description_updated"] = True
    if "estimated_cost" in updates:
        rec.estimated_cost = (
            Decimal(f"{updates['estimated_cost']:.2f}") if updates["estimated_cost"] is not None else None
        )
        changes["estimated_cost"] = updates["estimated_cost"]
    if "actual_cost" in updates:
        rec.actual_cost = (
            Decimal(f"{updates['actual_cost']:.2f}") if updates["actual_cost"] is not None else None
        )
        changes["actual_cost"] = updates["actual_cost"]
    if "scheduled_date" in updates:
        rec.scheduled_date = updates["scheduled_date"]
        changes["scheduled_date"] = str(updates["scheduled_date"]) if updates["scheduled_date"] else None
    if "completion_notes" in updates:
        rec.completion_notes = updates["completion_notes"].strip() if updates["completion_notes"] else None
        changes["completion_notes_updated"] = True
    if "status" in updates and updates["status"] is not None:
        changes["status"] = {"from": rec.status, "to": updates["status"]}
        rec.status = updates["status"]
        if updates["status"] == "in_progress" and rec.started_at is None:
            rec.started_at = now
        if updates["status"] == "completed":
            if rec.started_at is None:
                rec.started_at = now
            rec.completed_at = now

    if changes:
        _write_admin_log(
            db,
            admin=admin,
            request=request,
            action="UPDATE_MAINTENANCE",
            entity_type="maintenance_record",
            entity_id=rec.id,
            details={"report_id": rec.report_id, "changes": changes},
        )
        db.commit()
        db.refresh(rec)

    return _serialize_maintenance(rec)


@router.delete(
    "/maintenance/{record_id}",
    response_model=MessageResponse,
    summary="Delete a maintenance record (logged to admin_logs)",
)
def delete_maintenance_record(
    record_id: int,
    request: Request,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> MessageResponse:
    rec = db.get(MaintenanceRecord, record_id)
    if rec is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Maintenance record not found.")

    audit_details = {
        "report_id": rec.report_id,
        "maintenance_type": rec.maintenance_type,
        "previous_status": rec.status,
    }
    db.delete(rec)
    _write_admin_log(
        db,
        admin=admin,
        request=request,
        action="DELETE_MAINTENANCE",
        entity_type="maintenance_record",
        entity_id=record_id,
        details=audit_details,
    )
    db.commit()
    return MessageResponse(message=f"Maintenance record #{record_id} deleted.")


# ----------------- Immutable Audit Logs -----------------
@router.get("/logs", response_model=list[AdminLogItem], summary="Read immutable admin_logs audit trail")
def list_admin_logs(
    limit: int = Query(default=50, ge=1, le=200),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[AdminLogItem]:
    rows = db.scalars(
        select(AdminLog)
        .options(selectinload(AdminLog.admin))
        .order_by(AdminLog.created_at.desc(), AdminLog.id.desc())
        .limit(limit)
    ).all()
    return [_serialize_log(l) for l in rows]
