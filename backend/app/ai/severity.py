"""Documented physical road-damage severity assessment (STRICTLY SEPARATE from confidence).

Why this module does NOT use `confidence_score`:
  - YOLOv8's confidence score (0.0 to 1.0) measures how certain the neural network
    is that a bounding box contains a defect — NOT how dangerous or large the
    physical damage is.
  - A sharp photo of a tiny hairline crack can have confidence=0.95, while a
    large dangerous pothole in shadow can have confidence=0.40.

Method: `bbox_area_class_weighted_v1`
  - Uses ONLY bounding-box geometry (`box_area_ratio`) and road-defect class risk weight:
      box_area_ratio = (bbox_width * bbox_height) / (image_width * image_height)
      area_component = min(box_area_ratio / 0.15, 1.0) * 100.0
      severity_score = min(area_component * class_risk_weight, 100.0)
  - Thresholds:
      < 20.0        -> "low"
      20.0 - 44.99  -> "medium"
      45.0 - 74.99  -> "high"
      >= 75.0       -> "critical"

Limitation:
  - A single 2D photograph cannot directly measure physical pothole depth or camera
    distance. This method is an approximate visual screening heuristic and must be
    confirmed by human municipal inspection before prioritizing expensive repairs.
"""

from dataclasses import dataclass

SEVERITY_METHOD_NAME = "bbox_area_class_weighted_v1"
AREA_SATURATION_RATIO = 0.15  # Defect covering >= 15% of road image reaches max base area score

CLASS_RISK_WEIGHTS: dict[str, float] = {
    "pothole": 1.35,
    "alligator_crack": 1.20,
    "fatigue_crack": 1.20,
    "rutting": 1.15,
    "spalling": 1.10,
    "surface_defect": 1.10,
    "block_crack": 1.00,
    "edge_crack": 1.00,
    "crack": 0.85,
    "longitudinal_crack": 0.85,
    "transverse_crack": 0.85,
}

SEVERITY_RANK: dict[str, int] = {
    "unknown": 0,
    "low": 1,
    "medium": 2,
    "high": 3,
    "critical": 4,
}


@dataclass(frozen=True)
class SeverityAssessment:
    severity: str
    severity_score: float
    box_area_ratio: float
    class_weight: float
    severity_method: str = SEVERITY_METHOD_NAME


def normalize_damage_class(raw_name: str) -> str:
    """Map raw YOLO dataset labels (including RDD2022 codes) to readable class names."""
    cleaned = raw_name.strip().lower().replace("-", "_").replace(" ", "_")
    rdd_map = {
        "d00": "longitudinal_crack",
        "d10": "transverse_crack",
        "d20": "alligator_crack",
        "d40": "pothole",
        "d43": "surface_defect",
        "d44": "surface_defect",
    }
    return rdd_map.get(cleaned, cleaned or "surface_defect")


def assess_detection_severity(
    *,
    damage_type: str,
    bbox_x1: float,
    bbox_y1: float,
    bbox_x2: float,
    bbox_y2: float,
    image_width: int,
    image_height: int,
) -> SeverityAssessment:
    """Compute physical damage severity using ONLY bounding-box geometry and class risk.

    Notice `confidence_score` is intentionally NOT accepted as a parameter.
    """
    if image_width <= 0 or image_height <= 0:
        raise ValueError("Image dimensions must be positive integers.")

    width = max(0.0, float(bbox_x2) - float(bbox_x1))
    height = max(0.0, float(bbox_y2) - float(bbox_y1))
    image_area = float(image_width) * float(image_height)
    box_area_ratio = min(max((width * height) / image_area, 0.0), 1.0)

    normalized_class = normalize_damage_class(damage_type)
    class_weight = CLASS_RISK_WEIGHTS.get(normalized_class, 1.0)

    area_component = min(box_area_ratio / AREA_SATURATION_RATIO, 1.0) * 100.0
    score = round(min(area_component * class_weight, 100.0), 2)

    if score < 20.0:
        level = "low"
    elif score < 45.0:
        level = "medium"
    elif score < 75.0:
        level = "high"
    else:
        level = "critical"

    return SeverityAssessment(
        severity=level,
        severity_score=score,
        box_area_ratio=round(box_area_ratio, 6),
        class_weight=class_weight,
        severity_method=SEVERITY_METHOD_NAME,
    )


def summarize_overall_severity(assessments: list[str]) -> str:
    """Return the highest physical severity level across a report's detections."""
    if not assessments:
        return "unknown"
    return max(assessments, key=lambda lvl: SEVERITY_RANK.get(lvl, 0))


def get_severity_method_info() -> dict:
    """Return human-readable documentation of the severity scoring method for the API/UI."""
    return {
        "method_name": SEVERITY_METHOD_NAME,
        "uses_confidence_score": False,
        "formula": "severity_score = min((min(box_area_ratio / 0.15, 1.0) * 100) * class_risk_weight, 100)",
        "class_risk_weights": CLASS_RISK_WEIGHTS,
        "thresholds": {
            "low": "< 20.0",
            "medium": "20.0 - 44.99",
            "high": "45.0 - 74.99",
            "critical": ">= 75.0",
        },
        "limitation": (
            "Single 2D images cannot measure physical pothole depth or camera scale. "
            "Use this score only as a screening heuristic pending municipal field inspection."
        ),
    }
