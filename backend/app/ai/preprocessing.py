"""OpenCV preprocessing and bounding-box annotation pipeline for road images."""

from dataclasses import dataclass
from typing import Any

SEVERITY_BGR_COLORS: dict[str, tuple[int, int, int]] = {
    "low": (129, 185, 16),       # green
    "medium": (11, 158, 245),    # amber
    "high": (38, 115, 249),      # orange-red
    "critical": (68, 68, 239),   # red
    "unknown": (136, 148, 13),   # teal
}


@dataclass
class PreprocessedRoadImage:
    original_width: int
    original_height: int
    processed_width: int
    processed_height: int
    mean_brightness: float
    sharpness_laplacian_var: float
    clahe_applied: bool
    denoise_applied: bool
    image_bgr: Any  # numpy.ndarray


def check_opencv_available() -> tuple[bool, str | None]:
    """Check whether OpenCV (cv2) imports cleanly on this machine."""
    try:
        import cv2  # noqa: WPS433

        return True, str(cv2.__version__)
    except Exception:
        return False, None


def preprocess_road_image(image_bytes: bytes, max_dimension: int = 1280) -> PreprocessedRoadImage:
    """Decode, resize (aspect-preserving), enhance contrast (CLAHE), and denoise via OpenCV."""
    import cv2
    import numpy as np

    np_buffer = np.frombuffer(image_bytes, dtype=np.uint8)
    image = cv2.imdecode(np_buffer, cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError("OpenCV could not decode the uploaded image bytes.")

    orig_h, orig_w = image.shape[:2]

    # Aspect-ratio preserving resize so inference remains fast & consistent
    scale = min(1.0, float(max_dimension) / float(max(orig_h, orig_w)))
    if scale < 1.0:
        new_w = max(1, int(round(orig_w * scale)))
        new_h = max(1, int(round(orig_h * scale)))
        resized = cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_AREA)
    else:
        resized = image.copy()

    proc_h, proc_w = resized.shape[:2]

    # Measure basic image quality metrics BEFORE enhancement
    gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY)
    mean_brightness = round(float(gray.mean()), 2)
    sharpness = round(float(cv2.Laplacian(gray, cv2.CV_64F).var()), 2)

    # Apply LAB-space CLAHE contrast normalization to make cracks stand out in shadows
    lab = cv2.cvtColor(resized, cv2.COLOR_BGR2LAB)
    l_channel, a_channel, b_channel = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    l_enhanced = clahe.apply(l_channel)
    enhanced = cv2.cvtColor(cv2.merge((l_enhanced, a_channel, b_channel)), cv2.COLOR_LAB2BGR)

    # Mild edge-preserving bilateral denoise (reduces asphalt grain without blurring cracks)
    denoised = cv2.bilateralFilter(enhanced, d=5, sigmaColor=35, sigmaSpace=35)

    return PreprocessedRoadImage(
        original_width=orig_w,
        original_height=orig_h,
        processed_width=proc_w,
        processed_height=proc_h,
        mean_brightness=mean_brightness,
        sharpness_laplacian_var=sharpness,
        clahe_applied=True,
        denoise_applied=True,
        image_bgr=denoised,
    )


def annotate_detections(image_bgr: Any, detections: list[dict[str, Any]]) -> bytes:
    """Draw bounding boxes, damage classes, severity, and confidence labels onto an image."""
    import cv2

    canvas = image_bgr.copy()
    for det in detections:
        x1 = int(round(det["bbox_x1"]))
        y1 = int(round(det["bbox_y1"]))
        x2 = int(round(det["bbox_x2"]))
        y2 = int(round(det["bbox_y2"]))
        sev = str(det.get("severity", "unknown"))
        color = SEVERITY_BGR_COLORS.get(sev, SEVERITY_BGR_COLORS["unknown"])
        conf_pct = round(float(det.get("confidence_score", 0.0)) * 100)
        label = f"{det['damage_type']} | sev:{sev} | conf:{conf_pct}%"

        cv2.rectangle(canvas, (x1, y1), (x2, y2), color, thickness=2)
        (text_w, text_h), baseline = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.55, 1)
        top = max(y1 - text_h - baseline - 6, 0)
        cv2.rectangle(canvas, (x1, top), (x1 + text_w + 8, top + text_h + baseline + 6), color, -1)
        cv2.putText(
            canvas,
            label,
            (x1 + 4, top + text_h + 2),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (255, 255, 255),
            1,
            cv2.LINE_AA,
        )

    ok, encoded = cv2.imencode(".jpg", canvas, [int(cv2.IMWRITE_JPEG_QUALITY), 90])
    if not ok:
        raise ValueError("Failed to encode annotated image as JPEG.")
    return encoded.tobytes()
