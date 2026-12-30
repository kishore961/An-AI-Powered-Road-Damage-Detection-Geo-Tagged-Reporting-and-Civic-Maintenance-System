"""Phase 12 focused tests: admin analytics API, CSV export + formula-injection safety, and audit logging.

Run from backend/:
    .\\.venv\\Scripts\\python.exe tests\\test_phase12_analytics.py
"""

from decimal import Decimal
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
sys.path.insert(0, str(BACKEND_DIR))

from app.db.session import SessionLocal
from app.models.admin_log import AdminLog
from app.models.maintenance_record import MaintenanceRecord
from app.models.road_report import RoadReport
from app.models.user import User

BASE_URL = "http://127.0.0.1:8009"


def req_raw(path: str, method: str = "GET", body: dict | None = None, token: str | None = None) -> tuple[int, dict, str]:
    headers: dict[str, str] = {}
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(f"{BASE_URL}{path}", data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=15) as resp:
            return resp.status, dict(resp.headers.items()), resp.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        return exc.code, dict(exc.headers.items()), exc.read().decode("utf-8")


def wait_for_server(timeout_seconds: float = 15.0) -> bool:
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        try:
            code, _, _ = req_raw("/health")
            if code == 200:
                return True
        except Exception:
            time.sleep(0.25)
    return False


def main() -> int:
    run_id = uuid.uuid4().hex[:8].lower()
    email_u = f"p12_u_{run_id}@example.com"
    email_a = f"p12_a_{run_id}@example.com"
    pw = f"AnTest!{run_id}"
    report_ids: list[int] = []

    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8009", "--log-level", "warning"],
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
            print(f"[FAIL] uvicorn did not start on port 8009. stderr={stderr}")
            return 1

        print("=== RoadCare AI - Phase 12 Analytics & CSV Export Verification ===")

        _, _, ru_raw = req_raw("/api/v1/auth/register", "POST", {"full_name": "P12 Citizen", "email": email_u, "password": pw})
        _, _, ra_raw = req_raw("/api/v1/auth/register", "POST", {"full_name": "P12 Admin", "email": email_a, "password": pw})
        ru = json.loads(ru_raw)
        ra = json.loads(ra_raw)
        user_id = ru["user"]["id"]
        admin_id = ra["user"]["id"]
        tok_u = ru["access_token"]

        with SessionLocal() as db:
            db.get(User, admin_id).role = "admin"
            r1 = RoadReport(
                report_code=f"RC-A1-{run_id.upper()}",
                user_id=user_id,
                title="=HYPERLINK('bad')",
                image_url="https://example.invalid/a1.jpg",
                latitude=Decimal("13.082680"),
                longitude=Decimal("80.270718"),
                location_source="gps",
                status="resolved",
            )
            r2 = RoadReport(
                report_code=f"RC-A2-{run_id.upper()}",
                user_id=user_id,
                title="Normal Crack",
                image_url="https://example.invalid/a2.jpg",
                status="submitted",
            )
            db.add_all([r1, r2])
            db.flush()
            report_ids = [r1.id, r2.id]
            db.add(
                MaintenanceRecord(
                    report_id=r1.id,
                    created_by=admin_id,
                    maintenance_type="patching",
                    status="completed",
                    estimated_cost=Decimal("1000.00"),
                    actual_cost=Decimal("850.00"),
                )
            )
            db.commit()

        _, _, adm_raw = req_raw("/api/v1/auth/admin/login", "POST", {"email": email_a, "password": pw})
        tok_a = json.loads(adm_raw)["access_token"]

        # 1. RBAC checks
        for path in ("/api/v1/admin/analytics/summary", "/api/v1/admin/analytics/export/reports.csv"):
            c_un, _, _ = req_raw(path)
            c_us, _, _ = req_raw(path, token=tok_u)
            check(f"Authz GET {path}: unauth=401, citizen=403", c_un == 401 and c_us == 403, f"{c_un}/{c_us}")

        # 2. Real analytics summary
        code, _, sum_raw = req_raw("/api/v1/admin/analytics/summary", token=tok_a)
        summary = json.loads(sum_raw) if code == 200 else {}
        check(
            "GET /admin/analytics/summary returns real PostgreSQL metrics (200)",
            code == 200
            and summary.get("total_reports", 0) >= 2
            and summary.get("resolved_reports", 0) >= 1
            and summary.get("geo_tagged_reports", 0) >= 1
            and summary.get("total_actual_cost", 0) >= 850.0,
            f"reports={summary.get('total_reports')}, actual_cost={summary.get('total_actual_cost')}",
        )

        # 3. CSV export + formula injection neutralized + audit logged
        code, hdrs, csv_body = req_raw("/api/v1/admin/analytics/export/reports.csv?status=resolved", token=tok_a)
        ct = {k.lower(): v for k, v in hdrs.items()}.get("content-type", "")
        check(
            "CSV export returns text/csv, matching row, and neutralizes leading '='",
            code == 200
            and "text/csv" in ct
            and f"RC-A1-{run_id.upper()}" in csv_body
            and "'=HYPERLINK" in csv_body
            and f"RC-A2-{run_id.upper()}" not in csv_body,
            f"HTTP {code}, content-type={ct}",
        )

        with SessionLocal() as db:
            exp_log = db.scalar(
                select(AdminLog).where(AdminLog.admin_id == admin_id, AdminLog.action == "EXPORT_REPORTS_CSV")
            )
            check("EXPORT_REPORTS_CSV recorded in immutable admin_logs", exp_log is not None)

        if failures:
            print(f"\n[FAIL] Failed checks: {', '.join(failures)}")
            return 1

        print("\n[PASS] All Phase 12 Analytics & CSV Export checks passed!")
        return 0
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()

        try:
            with SessionLocal() as db:
                if report_ids:
                    db.execute(delete(MaintenanceRecord).where(MaintenanceRecord.report_id.in_(report_ids)))
                    db.execute(delete(RoadReport).where(RoadReport.id.in_(report_ids)))
                ids = list(db.scalars(select(User.id).where(User.email.in_([email_u, email_a]))).all())
                if ids:
                    db.execute(delete(AdminLog).where(AdminLog.admin_id.in_(ids)))
                    db.execute(delete(User).where(User.id.in_(ids)))
                db.commit()
            print("[CLEANUP] Removed temp users, reports, maintenance record, and admin logs.")
        except Exception as exc:
            print(f"[WARN] Cleanup error: {type(exc).__name__}: {exc}")


if __name__ == "__main__":
    sys.exit(main())
