"""Phase 10 focused tests: end-to-end complaint submission, tracking, GPS honesty, and ownership security.

Run from backend/:
    .\\.venv\\Scripts\\python.exe tests\\test_phase10_reports.py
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

from app.db.session import SessionLocal
from app.models.admin_log import AdminLog
from app.models.damage_detection import DamageDetection
from app.models.maintenance_record import MaintenanceRecord
from app.models.road_report import RoadReport
from app.models.user import User

BASE_URL = "http://127.0.0.1:8007"


def make_test_jpeg() -> bytes:
    import cv2
    import numpy as np

    img = np.full((240, 320, 3), 120, dtype=np.uint8)
    cv2.rectangle(img, (90, 80), (220, 170), (40, 40, 40), -1)
    ok, buf = cv2.imencode(".jpg", img)
    assert ok
    return buf.tobytes()


def json_req(path: str, method: str = "GET", body: dict | None = None, token: str | None = None) -> tuple[int, dict]:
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


def submit_report_multipart(fields: dict[str, str], file_bytes: bytes, token: str | None = None) -> tuple[int, dict]:
    boundary = f"----RoadCareReport{uuid.uuid4().hex}"
    chunks: list[bytes] = []
    for k, v in fields.items():
        chunks.append(
            f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode("utf-8")
        )
    chunks.append(
        (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="file"; filename="pothole.jpg"\r\n'
            f"Content-Type: image/jpeg\r\n\r\n"
        ).encode("utf-8")
        + file_bytes
        + f"\r\n--{boundary}--\r\n".encode("utf-8")
    )
    headers = {"Content-Type": f"multipart/form-data; boundary={boundary}"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(f"{BASE_URL}/api/v1/reports", data=b"".join(chunks), method="POST", headers=headers)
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
            code, _ = json_req("/health")
            if code == 200:
                return True
        except Exception:
            time.sleep(0.25)
    return False


def main() -> int:
    run_id = uuid.uuid4().hex[:8].lower()
    email_a = f"phase10_a_{run_id}@example.com"
    email_b = f"phase10_b_{run_id}@example.com"
    email_adm = f"phase10_adm_{run_id}@example.com"
    pw = f"RepTest!{run_id}"
    jpeg = make_test_jpeg()
    created_report_ids: list[int] = []
    created_uploads: list[str] = []

    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8007", "--log-level", "warning"],
        cwd=str(BACKEND_DIR),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )

    failures: list[str] = []

    def check(label: str, cond: bool, detail: str = "") -> None:
        print(f"[{'PASS' if cond else 'FAIL'}] {label}" + (f" ({detail})" if detail else ""))
        if not cond:
            failures.append(label)

    try:
        if not wait_for_server():
            proc.terminate()
            try:
                _, stderr = proc.communicate(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                _, stderr = proc.communicate(timeout=5)
            print(f"[FAIL] uvicorn did not start on port 8007. stderr={stderr}")
            return 1

        print("=== RoadCare AI - Phase 10 Complaint Submission & Tracking Verification ===")

        # 1. Unauthenticated blocked
        code, _ = json_req("/api/v1/reports/me")
        check("Unauthenticated GET /reports/me blocked (401)", code == 401, f"HTTP {code}")
        code, _ = submit_report_multipart({"title": "Anon report"}, jpeg)
        check("Unauthenticated POST /reports blocked (401)", code == 401, f"HTTP {code}")

        # 2. Register users
        _, ra = json_req("/api/v1/auth/register", "POST", {"full_name": "Reporter A", "email": email_a, "password": pw})
        _, rb = json_req("/api/v1/auth/register", "POST", {"full_name": "Reporter B", "email": email_b, "password": pw})
        _, radm = json_req("/api/v1/auth/register", "POST", {"full_name": "Report Admin", "email": email_adm, "password": pw})
        tok_a = ra["access_token"]
        tok_b = rb["access_token"]
        admin_id = radm["user"]["id"]
        with SessionLocal() as db:
            db.get(User, admin_id).role = "admin"
            db.commit()
        _, adm_login = json_req("/api/v1/auth/admin/login", "POST", {"email": email_adm, "password": pw})
        tok_adm = adm_login["access_token"]

        # 3. Half GPS pair rejected (422)
        code, _ = submit_report_multipart({"title": "Half GPS", "latitude": "13.08"}, jpeg, token=tok_a)
        check("Half GPS pair (lat without lng) rejected (422)", code == 422, f"HTTP {code}")

        # 4. Submit report WITH real GPS
        code, r1 = submit_report_multipart(
            {
                "title": "Deep Pothole near Bus Stop",
                "description": "Large hazard in left lane.",
                "location_address": "Anna Salai, Chennai",
                "landmark": "Metro Gate 2",
                "latitude": "13.082680",
                "longitude": "80.270718",
                "gps_accuracy_meters": "14.2",
                "location_source": "gps",
            },
            jpeg,
            token=tok_a,
        )
        if r1.get("id"):
            created_report_ids.append(r1["id"])
        if "/uploads/" in r1.get("image_url", ""):
            created_uploads.append(r1["image_url"].split("/uploads/")[-1])
        check(
            "Submit geo-tagged complaint persists missing_weights & real GPS (201)",
            code == 201
            and r1.get("ai_status") == "missing_weights"
            and r1.get("detections") == []
            and r1.get("overall_severity") == "unknown"
            and r1.get("latitude") == 13.08268
            and r1.get("location_source") == "gps",
            f"HTTP {code}, code={r1.get('report_code')}",
        )

        # 5. Submit report WITHOUT GPS -> NULL coords, location_source='unavailable'
        code, r2 = submit_report_multipart(
            {"title": "Surface Crack No GPS"},
            jpeg,
            token=tok_a,
        )
        if r2.get("id"):
            created_report_ids.append(r2["id"])
        if "/uploads/" in r2.get("image_url", ""):
            created_uploads.append(r2["image_url"].split("/uploads/")[-1])
        check(
            "Submit report without GPS keeps latitude/longitude NULL (no invented coords)",
            code == 201
            and r2.get("latitude") is None
            and r2.get("longitude") is None
            and r2.get("location_source") == "unavailable",
            f"HTTP {code}",
        )

        # 6. Verify 0 fabricated damage_detections rows in PostgreSQL
        with SessionLocal() as db:
            det_count = len(
                db.scalars(select(DamageDetection).where(DamageDetection.report_id.in_(created_report_ids))).all()
            )
            check("Zero fabricated damage_detections rows in PostgreSQL", det_count == 0, f"count={det_count}")

            # Add one real maintenance_record to r1 to test Report Details timeline
            db.add(
                MaintenanceRecord(
                    report_id=r1["id"],
                    created_by=admin_id,
                    contractor_name="Civic Works Unit A",
                    maintenance_type="inspection",
                    status="scheduled",
                    description="Initial field inspection scheduled.",
                )
            )
            db.commit()

        # 7. My Reports search & status filter
        code, my_list = json_req("/api/v1/reports/me?search=Bus%20Stop&status=submitted", token=tok_a)
        check(
            "GET /reports/me search + status filter returns matching owned report",
            code == 200 and my_list.get("total") == 1 and my_list["items"][0]["id"] == r1["id"],
            f"total={my_list.get('total')}",
        )

        # 8. Report Details includes maintenance timeline
        code, detail = json_req(f"/api/v1/reports/{r1['id']}", token=tok_a)
        check(
            "GET /reports/{id} returns maintenance timeline for owner",
            code == 200 and len(detail.get("maintenance_timeline", [])) == 1,
            f"timeline={len(detail.get('maintenance_timeline', []))}",
        )

        # 9. Cross-user ownership enforcement (User B blocked from User A's report!)
        code, _ = json_req(f"/api/v1/reports/{r1['id']}", token=tok_b)
        check("User B blocked from reading User A's report (403)", code == 403, f"HTTP {code}")

        code, _ = json_req(f"/api/v1/reports/{r1['id']}", method="PATCH", body={"title": "Hijacked"}, token=tok_b)
        check("User B blocked from editing User A's report (403)", code == 403, f"HTTP {code}")

        code, b_list = json_req("/api/v1/reports/me", token=tok_b)
        check("User B GET /reports/me is empty (isolation)", code == 200 and b_list.get("total") == 0)

        # 10. Owner cannot tamper with protected fields (422)
        code, _ = json_req(f"/api/v1/reports/{r1['id']}", method="PATCH", body={"status": "resolved"}, token=tok_a)
        check("Owner PATCH rejecting protected field `status` (422)", code == 422, f"HTTP {code}")

        # 11. Owner allowed to edit title while status=='submitted'
        code, patched = json_req(
            f"/api/v1/reports/{r1['id']}",
            method="PATCH",
            body={"title": "Deep Pothole near Bus Stop (Updated)"},
            token=tok_a,
        )
        check(
            "Owner PATCH updates allowed title field (200)",
            code == 200 and patched.get("title") == "Deep Pothole near Bus Stop (Updated)",
            f"HTTP {code}",
        )

        # 12. Admin allowed to view User A's report
        code, _ = json_req(f"/api/v1/reports/{r1['id']}", token=tok_adm)
        check("Admin allowed to read report details (200)", code == 200, f"HTTP {code}")

        if failures:
            print(f"\n[FAIL] Failed checks: {', '.join(failures)}")
            return 1

        print("\n[PASS] All Phase 10 Complaint Submission & Tracking checks passed!")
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
                if created_report_ids:
                    db.execute(delete(MaintenanceRecord).where(MaintenanceRecord.report_id.in_(created_report_ids)))
                    db.execute(delete(DamageDetection).where(DamageDetection.report_id.in_(created_report_ids)))
                    db.execute(delete(RoadReport).where(RoadReport.id.in_(created_report_ids)))
                ids = list(db.scalars(select(User.id).where(User.email.in_([email_a, email_b, email_adm]))).all())
                if ids:
                    db.execute(delete(AdminLog).where(AdminLog.admin_id.in_(ids)))
                    db.execute(delete(User).where(User.id.in_(ids)))
                db.commit()
            print(f"[CLEANUP] Removed {len(created_report_ids)} report(s), temp users, and {len(created_uploads)} upload file(s).")
        except Exception as exc:
            print(f"[WARN] Cleanup error: {type(exc).__name__}: {exc}")


if __name__ == "__main__":
    sys.exit(main())
