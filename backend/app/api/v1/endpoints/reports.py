"""Road damage complaint submission, tracking, and detail endpoints (/api/v1/reports/*).

Security & honesty guarantees:
  - Every endpoint requires Bearer JWT authentication.
  - Citizens can ONLY read/update their own reports; accessing another user's report returns 403.
  - GPS coordinates are optional; when missing/denied, stored as NULL (`location_source='unavailable'`).
  - YOLOv8 runs via Phase 9 detector; when weights are absent, persists `ai_status='missing_weights'`
    and zero `damage_detections` — never fabricates detections.
"""

from datetime import datetime, timezone
from decimal import Decimal
from typing import Literal, Optional
import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.ai.detector import run_road_damage_detection
from app.api.deps import get_current_user
from app.core.config import get_settings
from app.db.session import get_db
from app.models.damage_detection import DamageDetection
from app.models.maintenance_record import MaintenanceRecord
from app.models.road_report import RoadReport
from app.models.user import User
from app.schemas.report import (
    MaintenanceTimelineItem,
    MyReportsListResponse,
    ReportDetailResponse,
    ReportStatus,
    ReportSummaryItem,
    ReportUpdateRequest,
    SavedDetectionResponse,
)
from app.services.storage import (
    LOCAL_FALLBACK_NOTICE,
    ValidatedImage,
    store_validated_image,
    validate_uploaded_image,
)

router = APIRouter(prefix="/reports", tags=["Road Reports"])


def _generate_report_code() -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d")
    suffix = uuid.uuid4().hex[:6].upper()
    return f"RC-{stamp}-{suffix}"


def _serialize_detail(report: RoadReport, *, include_storage_notice: bool = False) -> ReportDetailResponse:
    notice = LOCAL_FALLBACK_NOTICE if (include_storage_notice and report.storage_provider == "local") else None
    ordered_maintenance = sorted(
        report.maintenance_records,
        key=lambda m: (m.created_at, m.id),
    )
    return ReportDetailResponse(
        id=report.id,
        report_code=report.report_code,
        user_id=report.user_id,
        title=report.title,
        description=report.description,
        image_url=report.image_url,
        image_public_id=report.image_public_id,
        storage_provider=report.storage_provider,
        annotated_image_url=report.annotated_image_url,
        original_filename=report.original_filename,
        mime_type=report.mime_type,
        file_size_bytes=report.file_size_bytes,
        storage_notice=notice,
        latitude=float(report.latitude) if report.latitude is not None else None,
        longitude=float(report.longitude) if report.longitude is not None else None,
        gps_accuracy_meters=(
            float(report.gps_accuracy_meters) if report.gps_accuracy_meters is not None else None
        ),
        location_address=report.location_address,
        landmark=report.landmark,
        location_source=report.location_source,
        ai_status=report.ai_status,
        overall_severity=report.overall_severity,
        severity_summary_method=report.severity_summary_method,
        ai_processed_at=report.ai_processed_at,
        ai_notes=report.ai_notes,
        status=report.status,
        priority=report.priority,
        admin_notes=report.admin_notes,
        verified_at=report.verified_at,
        resolved_at=report.resolved_at,
        created_at=report.created_at,
        updated_at=report.updated_at,
        detections=[
            SavedDetectionResponse(
                id=d.id,
                damage_type=d.damage_type,
                raw_class_name=d.raw_class_name,
                confidence_score=float(d.confidence_score),
                severity=d.severity,
                severity_score=float(d.severity_score) if d.severity_score is not None else None,
                severity_method=d.severity_method,
                bbox_x1=float(d.bbox_x1),
                bbox_y1=float(d.bbox_y1),
                bbox_x2=float(d.bbox_x2),
                bbox_y2=float(d.bbox_y2),
                image_width=d.image_width,
                image_height=d.image_height,
                box_area_ratio=float(d.box_area_ratio) if d.box_area_ratio is not None else None,
                model_name=d.model_name,
                created_at=d.created_at,
            )
            for d in report.detections
        ],
        maintenance_timeline=[
            MaintenanceTimelineItem(
                id=m.id,
                maintenance_type=m.maintenance_type,
                status=m.status,
                contractor_name=m.contractor_name,
                description=m.description,
                scheduled_date=m.scheduled_date,
                started_at=m.started_at,
                completed_at=m.completed_at,
                completion_notes=m.completion_notes,
                estimated_cost=float(m.estimated_cost) if m.estimated_cost is not None else None,
                actual_cost=float(m.actual_cost) if m.actual_cost is not None else None,
                created_at=m.created_at,
                updated_at=m.updated_at,
            )
            for m in ordered_maintenance
        ],
    )


def _get_report_with_ownership_check(report_id: int, current_user: User, db: Session) -> RoadReport:
    report = db.scalar(
        select(RoadReport)
        .options(
            selectinload(RoadReport.detections),
            selectinload(RoadReport.maintenance_records),
        )
        .where(RoadReport.id == report_id)
    )
    if report is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Road report not found.",
        )
    if report.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access this report.",
        )
    return report


@router.post(
    "",
    response_model=ReportDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit a road damage complaint with image, optional GPS, and AI check",
)
async def submit_road_report(
    request: Request,
    file: UploadFile = File(..., description="JPEG, PNG, or WebP road image"),
    title: str = Form(..., min_length=3, max_length=150),
    description: Optional[str] = Form(default=None, max_length=2000),
    location_address: Optional[str] = Form(default=None, max_length=300),
    landmark: Optional[str] = Form(default=None, max_length=150),
    latitude: Optional[float] = Form(default=None),
    longitude: Optional[float] = Form(default=None),
    gps_accuracy_meters: Optional[float] = Form(default=None),
    location_source: Literal["gps", "manual", "unavailable"] = Form(default="unavailable"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReportDetailResponse:
    """End-to-end complaint submission persisted to PostgreSQL."""
    clean_title = title.strip()
    if len(clean_title) < 3:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Report title must be at least 3 characters.",
        )

    # Validate GPS pair honesty & ranges
    if (latitude is None) != (longitude is None):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Both latitude and longitude must be provided together, or both omitted.",
        )
    if latitude is not None and not (-90.0 <= latitude <= 90.0):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Latitude must be between -90 and 90.",
        )
    if longitude is not None and not (-180.0 <= longitude <= 180.0):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Longitude must be between -180 and 180.",
        )
    if gps_accuracy_meters is not None and gps_accuracy_meters < 0:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="GPS accuracy must be non-negative.",
        )

    final_loc_source = location_source if latitude is not None else "unavailable"

    settings = get_settings()
    validated = await validate_uploaded_image(file, settings)
    base_url = str(request.base_url)
    stored_orig = store_validated_image(validated, settings, base_url)

    # Run real OpenCV preprocessing + YOLOv8 check (honest missing_weights if no .pt)
    try:
        ai_res = run_road_damage_detection(validated.content, settings)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    annotated_url: Optional[str] = None
    annotated_public_id: Optional[str] = None
    if ai_res.annotated_image_bytes:
        ann_img = ValidatedImage(
            content=ai_res.annotated_image_bytes,
            detected_mime="image/jpeg",
            extension=".jpg",
            original_filename=f"annotated_{validated.original_filename}.jpg",
            file_size_bytes=len(ai_res.annotated_image_bytes),
        )
        stored_ann = store_validated_image(ann_img, settings, base_url)
        annotated_url = stored_ann.image_url
        annotated_public_id = stored_ann.image_public_id

    mapped_ai_status = "failed" if ai_res.ai_status == "missing_dependency" else ai_res.ai_status
    now = datetime.now(timezone.utc)

    report = RoadReport(
        report_code=_generate_report_code(),
        user_id=current_user.id,
        title=clean_title,
        description=description.strip() if description and description.strip() else None,
        image_url=stored_orig.image_url,
        image_public_id=stored_orig.image_public_id,
        storage_provider=stored_orig.storage_provider,
        annotated_image_url=annotated_url,
        annotated_image_public_id=annotated_public_id,
        original_filename=validated.original_filename,
        mime_type=validated.detected_mime,
        file_size_bytes=validated.file_size_bytes,
        latitude=Decimal(f"{latitude:.6f}") if latitude is not None else None,
        longitude=Decimal(f"{longitude:.6f}") if longitude is not None else None,
        gps_accuracy_meters=(
            Decimal(f"{gps_accuracy_meters:.2f}")
            if (latitude is not None and gps_accuracy_meters is not None)
            else None
        ),
        location_address=(
            location_address.strip() if location_address and location_address.strip() else None
        ),
        landmark=landmark.strip() if landmark and landmark.strip() else None,
        location_source=final_loc_source,
        ai_status=mapped_ai_status,
        overall_severity=ai_res.overall_severity,
        severity_summary_method=ai_res.severity_method,
        ai_processed_at=now,
        ai_notes=ai_res.ai_notes,
        status="submitted",
        priority="medium",
    )
    db.add(report)
    db.flush()  # Obtain report.id before inserting child detections

    for det in ai_res.detections:
        db.add(
            DamageDetection(
                report_id=report.id,
                damage_type=det["damage_type"],
                raw_class_name=det.get("raw_class_name"),
                confidence_score=Decimal(str(det["confidence_score"])),
                severity=det["severity"],
                severity_score=Decimal(str(det["severity_score"])),
                severity_method=det["severity_method"],
                bbox_x1=Decimal(str(det["bbox_x1"])),
                bbox_y1=Decimal(str(det["bbox_y1"])),
                bbox_x2=Decimal(str(det["bbox_x2"])),
                bbox_y2=Decimal(str(det["bbox_y2"])),
                image_width=det["image_width"],
                image_height=det["image_height"],
                box_area_ratio=Decimal(str(det["box_area_ratio"])),
                model_name=ai_res.model_name,
                model_version=ai_res.model_version,
            )
        )

    db.commit()
    persisted = _get_report_with_ownership_check(report.id, current_user, db)
    return _serialize_detail(persisted, include_storage_notice=True)


@router.get(
    "/me",
    response_model=MyReportsListResponse,
    summary="List the signed-in user's road reports with search and status filter",
)
def list_my_reports(
    search: Optional[str] = Query(default=None, max_length=120),
    status_filter: Optional[ReportStatus] = Query(default=None, alias="status"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MyReportsListResponse:
    """Return ONLY reports belonging to `current_user.id`."""
    filters = [RoadReport.user_id == current_user.id]
    if status_filter is not None:
        filters.append(RoadReport.status == status_filter)
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        filters.append(
            or_(
                RoadReport.report_code.ilike(pattern),
                RoadReport.title.ilike(pattern),
                RoadReport.location_address.ilike(pattern),
            )
        )

    rows = db.scalars(
        select(RoadReport)
        .options(selectinload(RoadReport.detections))
        .where(*filters)
        .order_by(RoadReport.created_at.desc(), RoadReport.id.desc())
    ).all()

    items = [
        ReportSummaryItem(
            id=r.id,
            report_code=r.report_code,
            title=r.title,
            image_url=r.image_url,
            storage_provider=r.storage_provider,
            latitude=float(r.latitude) if r.latitude is not None else None,
            longitude=float(r.longitude) if r.longitude is not None else None,
            location_address=r.location_address,
            location_source=r.location_source,
            ai_status=r.ai_status,
            overall_severity=r.overall_severity,
            status=r.status,
            priority=r.priority,
            detection_count=len(r.detections),
            created_at=r.created_at,
            updated_at=r.updated_at,
        )
        for r in rows
    ]
    return MyReportsListResponse(total=len(items), items=items)


@router.get(
    "/{report_id}",
    response_model=ReportDetailResponse,
    summary="Get full details and maintenance timeline for an owned report (or admin)",
)
def get_report_detail(
    report_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReportDetailResponse:
    """Fetch a single report with detections and maintenance timeline."""
    report = _get_report_with_ownership_check(report_id, current_user, db)
    return _serialize_detail(report, include_storage_notice=True)


@router.patch(
    "/{report_id}",
    response_model=ReportDetailResponse,
    summary="Update allowed text fields on your own newly submitted report",
)
def update_my_report(
    report_id: int,
    payload: ReportUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReportDetailResponse:
    """Allow owner to edit title/description/address/landmark ONLY while status=='submitted'."""
    report = _get_report_with_ownership_check(report_id, current_user, db)
    if report.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the report owner may edit complaint text fields here.",
        )
    if report.status != "submitted":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Reports cannot be edited once review or maintenance has begun.",
        )

    updates = payload.model_dump(exclude_unset=True)
    if "title" in updates:
        if updates["title"] is None:
            raise HTTPException(status_code=422, detail="Title cannot be empty.")
        report.title = updates["title"]
    if "description" in updates:
        report.description = updates["description"]
    if "location_address" in updates:
        report.location_address = updates["location_address"]
    if "landmark" in updates:
        report.landmark = updates["landmark"]

    db.commit()
    refreshed = _get_report_with_ownership_check(report_id, current_user, db)
    return _serialize_detail(refreshed, include_storage_notice=True)
