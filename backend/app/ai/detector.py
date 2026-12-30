"""YOLOv8 road damage detector wrapper with strict missing-weights honesty.

NEVER uses a generic COCO model (yolov8n.pt) as a road-damage detector and
NEVER fabricates fake detections when trained weights are absent.
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

from app.ai.preprocessing import annotate_detections, check_opencv_available, preprocess_road_image
from app.ai.severity import (
    SEVERITY_METHOD_NAME,
    assess_detection_severity,
    normalize_damage_class,
    summarize_overall_severity,
)
from app.core.config import BACKEND_DIR, Settings

_MODEL_CACHE: dict[str, Any] = {}


@dataclass
class ModelAvailability:
    status: str  # "ready" | "missing_weights" | "missing_dependency"
    weights_path: str
    weights_exists: bool
    ultralytics_installed: bool
    opencv_available: bool
    opencv_version: Optional[str]
    message: str


@dataclass
class DetectionRunResult:
    ai_status: str  # "completed" | "no_damage_found" | "missing_weights" | "missing_dependency" | "failed"
    model_name: str
    model_version: Optional[str]
    overall_severity: str
    severity_method: str
    preprocessing: dict[str, Any]
    detections: list[dict[str, Any]] = field(default_factory=list)
    annotated_image_bytes: Optional[bytes] = None
    ai_notes: str = ""


def resolve_weights_path(settings: Settings) -> Path:
    raw = Path(settings.yolo_model_path)
    if raw.is_absolute():
        return raw
    return (BACKEND_DIR / raw).resolve()


def _check_ultralytics() -> bool:
    try:
        import ultralytics  # noqa: F401, WPS433

        return True
    except Exception:
        return False


def get_model_availability(settings: Settings) -> ModelAvailability:
    """Inspect real on-disk weights and library availability without downloading anything."""
    weights_path = resolve_weights_path(settings)
    weights_exists = weights_path.is_file()
    ultralytics_ok = _check_ultralytics()
    cv_ok, cv_version = check_opencv_available()

    rel_display = settings.yolo_model_path
    if not weights_exists:
        return ModelAvailability(
            status="missing_weights",
            weights_path=rel_display,
            weights_exists=False,
            ultralytics_installed=ultralytics_ok,
            opencv_available=cv_ok,
            opencv_version=cv_version,
            message=(
                f"Trained YOLOv8 road-damage weights were not found at '{rel_display}'. "
                "No detections were fabricated. Train or copy a road-damage model "
                "(see ai_training/TRAINING_GUIDE.md) to enable live inference."
            ),
        )

    if not ultralytics_ok:
        return ModelAvailability(
            status="missing_dependency",
            weights_path=rel_display,
            weights_exists=True,
            ultralytics_installed=False,
            opencv_available=cv_ok,
            opencv_version=cv_version,
            message=(
                f"Model weights exist at '{rel_display}', but `ultralytics` / `torch` are not "
                "installed in backend/.venv yet. Install them to run live YOLOv8 inference."
            ),
        )

    return ModelAvailability(
        status="ready",
        weights_path=rel_display,
        weights_exists=True,
        ultralytics_installed=True,
        opencv_available=cv_ok,
        opencv_version=cv_version,
        message=f"YOLOv8 road-damage weights loaded from '{rel_display}'.",
    )


def _load_yolo_model(weights_path: Path):
    cache_key = str(weights_path)
    if cache_key not in _MODEL_CACHE:
        from ultralytics import YOLO

        _MODEL_CACHE[cache_key] = YOLO(cache_key)
    return _MODEL_CACHE[cache_key]


def run_road_damage_detection(image_bytes: bytes, settings: Settings) -> DetectionRunResult:
    """Run real OpenCV preprocessing + YOLOv8 inference (or honest missing_weights return)."""
    availability = get_model_availability(settings)

    # Always run REAL OpenCV preprocessing & quality metrics when OpenCV is available
    if availability.opencv_available:
        pre = preprocess_road_image(image_bytes)
        preprocessing_meta = {
            "opencv_version": availability.opencv_version,
            "original_width": pre.original_width,
            "original_height": pre.original_height,
            "processed_width": pre.processed_width,
            "processed_height": pre.processed_height,
            "mean_brightness": pre.mean_brightness,
            "sharpness_laplacian_var": pre.sharpness_laplacian_var,
            "clahe_applied": pre.clahe_applied,
            "denoise_applied": pre.denoise_applied,
        }
    else:
        pre = None
        preprocessing_meta = {
            "opencv_version": None,
            "note": "OpenCV is not installed or blocked on this host.",
        }

    # Honest short-circuit: NEVER fabricate detections without trained weights
    if availability.status != "ready":
        return DetectionRunResult(
            ai_status=availability.status,
            model_name="road_damage_yolov8",
            model_version=None,
            overall_severity="unknown",
            severity_method=SEVERITY_METHOD_NAME,
            preprocessing=preprocessing_meta,
            detections=[],
            annotated_image_bytes=None,
            ai_notes=availability.message,
        )

    weights_path = resolve_weights_path(settings)
    model = _load_yolo_model(weights_path)
    target_image = pre.image_bgr if pre is not None else None
    if target_image is None:
        return DetectionRunResult(
            ai_status="failed",
            model_name=weights_path.name,
            model_version=None,
            overall_severity="unknown",
            severity_method=SEVERITY_METHOD_NAME,
            preprocessing=preprocessing_meta,
            ai_notes="OpenCV preprocessing is required before running YOLOv8 inference.",
        )

    results = model.predict(
        source=target_image,
        conf=settings.yolo_confidence_threshold,
        verbose=False,
    )

    detections: list[dict[str, Any]] = []
    names = getattr(model, "names", {}) or {}
    for result in results:
        boxes = getattr(result, "boxes", None)
        if boxes is None:
            continue
        for box in boxes:
            xyxy = box.xyxy[0].tolist()
            cls_idx = int(box.cls[0].item())
            conf = float(box.conf[0].item())
            raw_name = str(names.get(cls_idx, f"class_{cls_idx}"))
            damage_type = normalize_damage_class(raw_name)

            # Physical severity computed strictly WITHOUT confidence_score
            sev = assess_detection_severity(
                damage_type=damage_type,
                bbox_x1=xyxy[0],
                bbox_y1=xyxy[1],
                bbox_x2=xyxy[2],
                bbox_y2=xyxy[3],
                image_width=pre.processed_width,
                image_height=pre.processed_height,
            )

            detections.append(
                {
                    "damage_type": damage_type,
                    "raw_class_name": raw_name,
                    "confidence_score": round(conf, 4),
                    "severity": sev.severity,
                    "severity_score": sev.severity_score,
                    "severity_method": sev.severity_method,
                    "bbox_x1": round(float(xyxy[0]), 2),
                    "bbox_y1": round(float(xyxy[1]), 2),
                    "bbox_x2": round(float(xyxy[2]), 2),
                    "bbox_y2": round(float(xyxy[3]), 2),
                    "image_width": pre.processed_width,
                    "image_height": pre.processed_height,
                    "box_area_ratio": sev.box_area_ratio,
                }
            )

    if not detections:
        return DetectionRunResult(
            ai_status="no_damage_found",
            model_name=weights_path.name,
            model_version="custom",
            overall_severity="unknown",
            severity_method=SEVERITY_METHOD_NAME,
            preprocessing=preprocessing_meta,
            detections=[],
            annotated_image_bytes=None,
            ai_notes=(
                f"Inference completed with threshold {settings.yolo_confidence_threshold}; "
                "no road damage exceeded the confidence threshold."
            ),
        )

    overall_sev = summarize_overall_severity([d["severity"] for d in detections])
    annotated_bytes = annotate_detections(pre.image_bgr, detections)
    return DetectionRunResult(
        ai_status="completed",
        model_name=weights_path.name,
        model_version="custom",
        overall_severity=overall_sev,
        severity_method=SEVERITY_METHOD_NAME,
        preprocessing=preprocessing_meta,
        detections=detections,
        annotated_image_bytes=annotated_bytes,
        ai_notes=f"Detected {len(detections)} road defect(s) using {weights_path.name}.",
    )
