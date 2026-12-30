"""AI detection & monitoring endpoints (/api/v1/ai/*)."""

from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ai.detector import get_model_availability, run_road_damage_detection
from app.ai.severity import get_severity_method_info
from app.api.deps import get_current_user, require_admin
from app.core.config import get_settings
from app.db.session import get_db
from app.models.damage_detection import DamageDetection
from app.models.road_report import RoadReport
from app.models.user import User
from app.schemas.detection import (
    AdminAIMonitoringResponse,
    AdminAIRecentReport,
    AIStatusResponse,
    DetectionBoxResponse,
    DetectionRunResponse,
)
from app.services.storage import ValidatedImage, store_validated_image, validate_uploaded_image

router = APIRouter(prefix="/ai", tags=["AI Detection & Monitoring"])


def _build_ai_status_response() -> AIStatusResponse:
    settings = get_settings()
    avail = get_model_availability(settings)
    return AIStatusResponse(
        model_status=avail.status,
        weights_path=avail.weights_path,
        weights_exists=avail.weights_exists,
        ultralytics_installed=avail.ultralytics_installed,
        opencv_available=avail.opencv_available,
        opencv_version=avail.opencv_version,
        confidence_threshold=settings.yolo_confidence_threshold,
        message=avail.message,
        severity_methodology=get_severity_method_info(),
    )


@router.get(
    "/status",
    response_model=AIStatusResponse,
    summary="Get YOLOv8 model weights, OpenCV, and severity method status",
)
def get_ai_status(
    _current_user: User = Depends(get_current_user),
) -> AIStatusResponse:
    """Return honest live readiness status for YOLOv8 and OpenCV."""
    return _build_ai_status_response()


@router.post(
    "/detect",
    response_model=DetectionRunResponse,
    summary="Preprocess road image with OpenCV and run YOLOv8 (or return missing_weights)",
)
async def detect_road_damage(
    request: Request,
    file: UploadFile = File(..., description="JPEG, PNG, or WebP road image"),
    report_id: Optional[int] = Form(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DetectionRunResponse:
    """Run real OpenCV preprocessing and YOLOv8 detection.

    When `road_damage_yolov8.pt` is absent, explicitly returns
    `ai_status="missing_weights"` and `detections=[]` — never fabricates results.
    """
    settings = get_settings()

    # Optional ownership check if caller attaches detection to an existing report
    target_report: Optional[RoadReport] = None
    if report_id is not None:
        target_report = db.get(RoadReport, report_id)
        if target_report is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Referenced road report was not found.",
            )
        if target_report.user_id != current_user.id and current_user.role != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to run AI detection on this report.",
            )

    validated = await validate_uploaded_image(file, settings)
    base_url = str(request.base_url)
    stored_orig = store_validated_image(validated, settings, base_url)

    try:
        run_res = run_road_damage_detection(validated.content, settings)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    annotated_url: Optional[str] = None
    annotated_public_id: Optional[str] = None
    if run_res.annotated_image_bytes:
        annotated_img = ValidatedImage(
            content=run_res.annotated_image_bytes,
            detected_mime="image/jpeg",
            extension=".jpg",
            original_filename=f"annotated_{validated.original_filename}.jpg",
            file_size_bytes=len(run_res.annotated_image_bytes),
        )
        stored_ann = store_validated_image(annotated_img, settings, base_url)
        annotated_url = stored_ann.image_url
        annotated_public_id = stored_ann.image_public_id

    now = datetime.now(timezone.utc)

    # Persist real AI status & any real detections if attached to a road report
    if target_report is not None:
        mapped_ai_status = (
            "failed" if run_res.ai_status == "missing_dependency" else run_res.ai_status
        )
        target_report.ai_status = mapped_ai_status
        target_report.overall_severity = run_res.overall_severity
        target_report.severity_summary_method = run_res.severity_method
        target_report.ai_processed_at = now
        target_report.ai_notes = run_res.ai_notes
        if annotated_url:
            target_report.annotated_image_url = annotated_url
            target_report.annotated_image_public_id = annotated_public_id

        for det in run_res.detections:
            db.add(
                DamageDetection(
                    report_id=target_report.id,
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
                    model_name=run_res.model_name,
                    model_version=run_res.model_version,
                )
            )
        db.commit()

    return DetectionRunResponse(
        ai_status=run_res.ai_status,
        model_name=run_res.model_name,
        model_version=run_res.model_version,
        overall_severity=run_res.overall_severity,
        severity_method=run_res.severity_method,
        ai_notes=run_res.ai_notes,
        original_image_url=stored_orig.image_url,
        original_storage_provider=stored_orig.storage_provider,
        annotated_image_url=annotated_url,
        storage_notice=stored_orig.storage_notice,
        preprocessing=run_res.preprocessing,
        detections=[DetectionBoxResponse(**d) for d in run_res.detections],
        report_id=target_report.id if target_report is not None else None,
        processed_at=now,
    )


@router.get(
    "/admin/monitoring",
    response_model=AdminAIMonitoringResponse,
    summary="Admin AI monitoring statistics (real PostgreSQL aggregates)",
)
def get_admin_ai_monitoring(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminAIMonitoringResponse:
    """Return live model status and real detection aggregates for administrators."""
    total_reports = int(db.scalar(select(func.count(RoadReport.id))) or 0)

    ai_status_rows = db.execute(
        select(RoadReport.ai_status, func.count(RoadReport.id)).group_by(RoadReport.ai_status)
    ).all()
    reports_by_ai_status = {str(st): int(cnt) for st, cnt in ai_status_rows}

    total_detections = int(db.scalar(select(func.count(DamageDetection.id))) or 0)

    type_rows = db.execute(
        select(DamageDetection.damage_type, func.count(DamageDetection.id)).group_by(
            DamageDetection.damage_type
        )
    ).all()
    detections_by_type = {str(dt): int(cnt) for dt, cnt in type_rows}

    sev_rows = db.execute(
        select(DamageDetection.severity, func.count(DamageDetection.id)).group_by(
            DamageDetection.severity
        )
    ).all()
    detections_by_severity = {str(sv): int(cnt) for sv, cnt in sev_rows}

    avg_conf_raw = db.scalar(select(func.avg(DamageDetection.confidence_score)))
    avg_conf = round(float(avg_conf_raw), 4) if avg_conf_raw is not None else None

    recent_rows = db.scalars(
        select(RoadReport).order_by(RoadReport.updated_at.desc(), RoadReport.id.desc()).limit(10)
    ).all()

    return AdminAIMonitoringResponse(
        model_status=_build_ai_status_response(),
        total_reports=total_reports,
        reports_by_ai_status=reports_by_ai_status,
        total_detections=total_detections,
        detections_by_type=detections_by_type,
        detections_by_severity=detections_by_severity,
        avg_confidence_score=avg_conf,
        recent_reports=[AdminAIRecentReport.model_validate(r, from_attributes=True) for r in recent_rows],
    )
