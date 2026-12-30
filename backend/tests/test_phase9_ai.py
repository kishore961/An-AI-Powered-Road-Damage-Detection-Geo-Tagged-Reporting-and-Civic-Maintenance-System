"""Phase 9 focused tests: OpenCV preprocessing/annotation, severity separation, YOLOv8 missing_weights honesty, and RBAC.

Tests against an ephemeral uvicorn server on 127.0.0.1:8006 and live PostgreSQL `roadcare_db`.
Always cleans up temporary files and users in finally block.

Run from backend/:
    .\\.venv\\Scripts\\python.exe tests\\test_phase9_ai.py
"""

import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

from sqlalchemy import delete, select

BACKEND_DIR = Path(__file__).resolve().parents[1]
UPLOADS_DIR = BACKEND_DIR / "uploads"
sys.path.insert(0, str(BACKEND_DIR))

from app.ai.preprocessing import annotate_detections, check_opencv_available, preprocess_road_image
from app.ai.severity import assess_detection_severity, summarize_overall_severity
from app.db.session import SessionLocal
from app.models.admin_log import AdminLog
from app.models.user import User

BASE_URL = "http://127.0.0.1:8006"


def make_test_jpeg_bytes() -> bytes:
    import cv2
    import numpy as np

    # Create a simple 320x240 asphalt-grey synthetic image purely for pipeline testing
    img = np.full((240, 320, 3), 110, dtype=np.uint8)
    cv2.rectangle(img, (80, 90), (200, 170), (50, 50, 50), -1)
    ok, buf = cv2.imencode(".jpg", img)
    assert ok
    return buf.tobytes()


def json_request(path: str, method: str = "GET", body: dict | None = None, token: str | None = None) -> tuple[int, dict]:
    headers: dict[str, str] = {}
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(f"{BASE_URL}{path}", data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8")
        return exc.code, json.loads(raw) if raw.startswith("{") else {"raw": raw}


def multipart_detect(file_bytes: bytes, token: str | None = None) -> tuple[int, dict]:
    boundary = f"----RoadCareAIBoundary{uuid.uuid4().hex}"
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="road_sample.jpg"\r\n'
        f"Content-Type: image/jpeg\r\n\r\n"
    ).encode("utf-8") + file_bytes + f"\r\n--{boundary}--\r\n".encode("utf-8")

    headers = {"Content-Type": f"multipart/form-data; boundary={boundary}"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(f"{BASE_URL}/api/v1/ai/detect", data=body, method="POST", headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8")
        return exc.code, json.loads(raw) if raw.startswith("{") else {"raw": raw}


def wait_for_server(timeout_seconds: float = 15.0) -> bool:
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        try:
            code, _ = json_request("/health")
            if code == 200:
                return True
        except Exception:
            time.sleep(0.25)
    return False


def main() -> int:
    failures: list[str] = []

    def check(label: str, condition: bool, detail: str = "") -> None:
        suffix = f" ({detail})" if detail else ""
        print(f"[{'PASS' if condition else 'FAIL'}] {label}{suffix}")
        if not condition:
            failures.append(label)

    print("=== RoadCare AI - Phase 9 YOLOv8 & OpenCV Verification ===")

    # 1. Unit check: OpenCV available
    cv_ok, cv_ver = check_opencv_available()
    check("OpenCV (cv2) imports cleanly on Windows", cv_ok, f"version={cv_ver}")

    # 2. Unit check: Severity method strictly independent of confidence
    small_crack = assess_detection_severity(
        damage_type="crack",
        bbox_x1=10,
        bbox_y1=10,
        bbox_x2=30,
        bbox_y2=30,
        image_width=640,
        image_height=480,
    )
    large_pothole = assess_detection_severity(
        damage_type="pothole",
        bbox_x1=50,
        bbox_y1=50,
        bbox_x2=350,
        bbox_y2=250,
        image_width=640,
        image_height=480,
    )
    check(
        "Severity method separates physical damage geometry/class (no confidence input)",
        small_crack.severity == "low"
        and large_pothole.severity == "critical"
        and summarize_overall_severity([small_crack.severity, large_pothole.severity]) == "critical",
        f"crack={small_crack.severity}({small_crack.severity_score}), pothole={large_pothole.severity}({large_pothole.severity_score})",
    )

    # 3. Unit check: OpenCV preprocess + annotation produce real JPEG bytes
    jpeg_bytes = make_test_jpeg_bytes()
    pre = preprocess_road_image(jpeg_bytes)
    ann_bytes = annotate_detections(
        pre.image_bgr,
        [
            {
                "damage_type": "pothole",
                "confidence_score": 0.72,
                "severity": "medium",
                "bbox_x1": 80,
                "bbox_y1": 90,
                "bbox_x2": 200,
                "bbox_y2": 170,
            }
        ],
    )
    check(
        "OpenCV preprocessing & bounding-box annotation work end-to-end",
        pre.processed_width == 320
        and pre.processed_height == 240
        and pre.clahe_applied
        and ann_bytes[:3] == b"\xff\xd8\xff",
        f"annotated_bytes={len(ann_bytes)}",
    )

    # 4. Live API checks
    run_id = uuid.uuid4().hex[:8].lower()
    email_u = f"phase9_u_{run_id}@example.com"
    email_a = f"phase9_a_{run_id}@example.com"
    pw = f"AiTest!{run_id}"
    created_uploads: list[str] = []

    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            "8006",
            "--log-level",
            "warning",
        ],
        cwd=str(BACKEND_DIR),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )

    try:
        if not wait_for_server():
            proc.terminate()
            try:
                _, stderr = proc.communicate(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                _, stderr = proc.communicate(timeout=5)
            print(f"[FAIL] uvicorn did not start on port 8006. stderr={stderr}")
            return 1

        code, _ = json_request("/api/v1/ai/status")
        check("Unauthenticated GET /ai/status blocked (401)", code == 401, f"HTTP {code}")

        _, reg_u = json_request("/api/v1/auth/register", "POST", {"full_name": "AI Citizen", "email": email_u, "password": pw})
        _, reg_a = json_request("/api/v1/auth/register", "POST", {"full_name": "AI Admin", "email": email_a, "password": pw})
        user_token = reg_u["access_token"]
        admin_id = reg_a["user"]["id"]
        with SessionLocal() as db:
            db.get(User, admin_id).role = "admin"
            db.commit()
        _, adm_login = json_request("/api/v1/auth/admin/login", "POST", {"email": email_a, "password": pw})
        admin_token = adm_login["access_token"]

        code, status_res = json_request("/api/v1/ai/status", token=user_token)
        check(
            "GET /ai/status honestly reports missing_weights & uses_confidence_score=false",
            code == 200
            and status_res.get("model_status") == "missing_weights"
            and status_res.get("weights_exists") is False
            and status_res.get("opencv_available") is True
            and status_res.get("severity_methodology", {}).get("uses_confidence_score") is False,
            f"model_status={status_res.get('model_status')}, cv={status_res.get('opencv_version')}",
        )

        code, det_res = multipart_detect(jpeg_bytes, token=user_token)
        orig_url = det_res.get("original_image_url", "")
        if "/uploads/" in orig_url:
            created_uploads.append(orig_url.split("/uploads/")[-1])
        check(
            "POST /ai/detect returns missing_weights, empty detections, real OpenCV metrics",
            code == 200
            and det_res.get("ai_status") == "missing_weights"
            and det_res.get("detections") == []
            and det_res.get("overall_severity") == "unknown"
            and det_res.get("annotated_image_url") is None
            and det_res.get("preprocessing", {}).get("processed_width") == 320,
            f"ai_status={det_res.get('ai_status')}, detections={len(det_res.get('detections', []))}",
        )

        # RBAC: citizen blocked from admin monitoring
        code, _ = json_request("/api/v1/ai/admin/monitoring", token=user_token)
        check("Citizen blocked from GET /ai/admin/monitoring (403)", code == 403, f"HTTP {code}")

        code, mon_res = json_request("/api/v1/ai/admin/monitoring", token=admin_token)
        check(
            "Admin allowed on GET /ai/admin/monitoring with real DB fields (200)",
            code == 200
            and mon_res.get("model_status", {}).get("model_status") == "missing_weights"
            and isinstance(mon_res.get("total_reports"), int)
            and isinstance(mon_res.get("total_detections"), int),
            f"total_reports={mon_res.get('total_reports')}, total_detections={mon_res.get('total_detections')}",
        )

        if failures:
            print(f"\n[FAIL] Failed checks: {', '.join(failures)}")
            return 1

        print("\n[PASS] All Phase 9 YOLOv8 & OpenCV checks passed!")
        return 0
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()

        for fname in created_uploads:
            fp = UPLOADS_DIR / fname
            if fp.exists():
                fp.unlink()

        try:
            with SessionLocal() as db:
                ids = list(db.scalars(select(User.id).where(User.email.in_([email_u, email_a]))).all())
                if ids:
                    db.execute(delete(AdminLog).where(AdminLog.admin_id.in_(ids)))
                    db.execute(delete(User).where(User.id.in_(ids)))
                    db.commit()
            print(f"[CLEANUP] Removed temp users, admin logs, and {len(created_uploads)} upload file(s).")
        except Exception as exc:
            print(f"[WARN] Cleanup error: {type(exc).__name__}: {exc}")


if __name__ == "__main__":
    sys.exit(main())
