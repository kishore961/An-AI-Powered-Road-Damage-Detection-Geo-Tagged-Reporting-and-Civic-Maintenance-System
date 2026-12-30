"""Phase 11 focused tests: admin RBAC, user management, complaint verification, maintenance CRUD, and immutable admin_logs.

Run from backend/:
    .\\.venv\\Scripts\\python.exe tests\\test_phase11_admin.py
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
sys.path.insert(0, str(BACKEND_DIR))

from app.db.session import SessionLocal
from app.models.admin_log import AdminLog
from app.models.maintenance_record import MaintenanceRecord
from app.models.road_report import RoadReport
from app.models.user import User

BASE_URL = "http://127.0.0.1:8008"


def req(path: str, method: str = "GET", body: dict | None = None, token: str | None = None) -> tuple[int, dict | list]:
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
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8")
        return exc.code, json.loads(raw) if raw.startswith(("{", "[")) else {"raw": raw}


def wait_for_server(timeout_seconds: float = 15.0) -> bool:
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        try:
            code, _ = req("/health")
            if code == 200:
                return True
        except Exception:
            time.sleep(0.25)
    return False


def main() -> int:
    run_id = uuid.uuid4().hex[:8].lower()
    email_user = f"p11_u_{run_id}@example.com"
    email_admin = f"p11_a_{run_id}@example.com"
    pw = f"AdmTest!{run_id}"
    report_code = f"RC-P11-{run_id.upper()}"
    report_id = None

    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8008", "--log-level", "warning"],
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
            print(f"[FAIL] uvicorn did not start on port 8008. stderr={stderr}")
            return 1

        print("=== RoadCare AI - Phase 11 Admin & Maintenance Verification ===")

        # 1. Create citizen + admin + report
        _, ru = req("/api/v1/auth/register", "POST", {"full_name": "Citizen P11", "email": email_user, "password": pw})
        _, ra = req("/api/v1/auth/register", "POST", {"full_name": "Admin P11", "email": email_admin, "password": pw})
        user_id = ru["user"]["id"]
        admin_id = ra["user"]["id"]
        tok_u = ru["access_token"]
        with SessionLocal() as db:
            db.get(User, admin_id).role = "admin"
            r = RoadReport(report_code=report_code, user_id=user_id, title="P11 Pothole", image_url="https://example.invalid/p11.jpg")
            db.add(r)
            db.commit()
            report_id = r.id
        _, adm_login = req("/api/v1/auth/admin/login", "POST", {"email": email_admin, "password": pw})
        tok_a = adm_login["access_token"]

        # 2. Authorization checks: citizen blocked (403) & unauthenticated blocked (401)
        for path, method, body in (
            ("/api/v1/admin/overview", "GET", None),
            ("/api/v1/admin/users", "GET", None),
            (f"/api/v1/admin/users/{user_id}", "PATCH", {"is_active": False}),
            ("/api/v1/admin/reports", "GET", None),
            (f"/api/v1/admin/reports/{report_id}", "PATCH", {"status": "verified"}),
            ("/api/v1/admin/maintenance", "GET", None),
            ("/api/v1/admin/maintenance", "POST", {"report_id": report_id, "maintenance_type": "patching"}),
            ("/api/v1/admin/logs", "GET", None),
        ):
            c_unauth, _ = req(path, method, body)
            c_user, _ = req(path, method, body, token=tok_u)
            check(f"Authz {method} {path}: unauth=401, citizen=403", c_unauth == 401 and c_user == 403, f"{c_unauth}/{c_user}")

        # 3. Admin overview
        code, ov = req("/api/v1/admin/overview", token=tok_a)
        check("GET /admin/overview returns real KPIs (200)", code == 200 and ov["total_reports"] >= 1, f"users={ov.get('total_users')}")

        # 4. Self-protection rules
        code, _ = req(f"/api/v1/admin/users/{admin_id}", "PATCH", {"is_active": False}, token=tok_a)
        check("Admin cannot deactivate self (409)", code == 409, f"HTTP {code}")
        code, _ = req(f"/api/v1/admin/users/{admin_id}", "PATCH", {"role": "user"}, token=tok_a)
        check("Admin cannot demote self (409)", code == 409, f"HTTP {code}")

        # 5. Toggle citizen active state
        code, u_upd = req(f"/api/v1/admin/users/{user_id}", "PATCH", {"is_active": False}, token=tok_a)
        check("Admin deactivates citizen (200)", code == 200 and u_upd["is_active"] is False, f"HTTP {code}")
        req(f"/api/v1/admin/users/{user_id}", "PATCH", {"is_active": True}, token=tok_a)

        # 6. Verify complaint + update status/priority/notes
        code, r_upd = req(
            f"/api/v1/admin/reports/{report_id}",
            "PATCH",
            {"status": "verified", "priority": "high", "admin_notes": "Verified via inspection."},
            token=tok_a,
        )
        check(
            "Admin verifies complaint & sets verified_at (200)",
            code == 200 and r_upd["status"] == "verified" and r_upd["priority"] == "high" and bool(r_upd["verified_at"]),
            f"HTTP {code}",
        )

        # 7. Maintenance CRUD: Create -> Read -> Update -> Delete
        code, m_new = req(
            "/api/v1/admin/maintenance",
            "POST",
            {
                "report_id": report_id,
                "maintenance_type": "patching",
                "contractor_name": "Metro Roads Crew",
                "description": "Fill and compact pothole.",
                "estimated_cost": 4500.50,
                "status": "scheduled",
            },
            token=tok_a,
        )
        maint_id = m_new.get("id")
        check("POST /admin/maintenance creates work order (201)", code == 201 and bool(maint_id), f"id={maint_id}")

        code, m_list = req(f"/api/v1/admin/maintenance?report_id={report_id}", token=tok_a)
        check("GET /admin/maintenance lists history (200)", code == 200 and any(x["id"] == maint_id for x in m_list))

        code, m_upd = req(
            f"/api/v1/admin/maintenance/{maint_id}",
            "PATCH",
            {"status": "completed", "actual_cost": 4200.00, "completion_notes": "Patch cured and opened."},
            token=tok_a,
        )
        check(
            "PATCH /admin/maintenance marks completed & sets completed_at (200)",
            code == 200 and m_upd["status"] == "completed" and bool(m_upd["completed_at"]) and m_upd["actual_cost"] == 4200.0,
        )

        code, _ = req(f"/api/v1/admin/maintenance/{maint_id}", "DELETE", token=tok_a)
        check("DELETE /admin/maintenance deletes record (200)", code == 200, f"HTTP {code}")

        # 8. Confirm immutable admin_logs recorded ALL actions!
        with SessionLocal() as db:
            actions = set(
                db.scalars(select(AdminLog.action).where(AdminLog.admin_id == admin_id)).all()
            )
        expected = {"ADMIN_LOGIN", "UPDATE_USER", "VERIFY_REPORT", "CREATE_MAINTENANCE", "UPDATE_MAINTENANCE", "DELETE_MAINTENANCE"}
        check("All admin actions recorded in immutable admin_logs", expected.issubset(actions), f"actions={sorted(actions)}")

        # 9. Confirm admin_logs has no DELETE endpoint (immutable)
        code, _ = req("/api/v1/admin/logs/1", "DELETE", token=tok_a)
        check("admin_logs has no DELETE endpoint (immutable, 404/405)", code in (404, 405), f"HTTP {code}")

        if failures:
            print(f"\n[FAIL] Failed checks: {', '.join(failures)}")
            return 1

        print("\n[PASS] All Phase 11 Admin & Maintenance checks passed!")
        return 0
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()

        try:
            with SessionLocal() as db:
                if report_id:
                    db.execute(delete(MaintenanceRecord).where(MaintenanceRecord.report_id == report_id))
                    db.execute(delete(RoadReport).where(RoadReport.id == report_id))
                ids = list(db.scalars(select(User.id).where(User.email.in_([email_user, email_admin]))).all())
                if ids:
                    db.execute(delete(AdminLog).where(AdminLog.admin_id.in_(ids)))
                    db.execute(delete(User).where(User.id.in_(ids)))
                db.commit()
            print("[CLEANUP] Removed temporary users, report, maintenance records, and admin logs.")
        except Exception as exc:
            print(f"[WARN] Cleanup error: {type(exc).__name__}: {exc}")


if __name__ == "__main__":
    sys.exit(main())
