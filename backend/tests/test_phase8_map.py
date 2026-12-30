"""Phase 8 focused tests: GPS & OpenStreetMap map-locations API.

Uses an ephemeral uvicorn server on 127.0.0.1:8005 and live PostgreSQL `roadcare_db`.
Creates temporary citizen/admin users and geo-tagged + coordinate-less reports, then
ALWAYS deletes all temporary rows in a finally block.

Run from backend/:
    .\\.venv\\Scripts\\python.exe tests\\test_phase8_map.py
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
from app.models.road_report import RoadReport
from app.models.user import User

BASE_URL = "http://127.0.0.1:8005"


def request(path: str, method: str = "GET", body: dict | None = None, token: str | None = None) -> tuple[int, dict]:
    headers: dict[str, str] = {}
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(f"{BASE_URL}{path}", data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8")
        return exc.code, json.loads(raw) if raw.startswith("{") else {"raw": raw}


def wait_for_server(timeout_seconds: float = 15.0) -> bool:
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        try:
            code, _ = request("/health")
            if code == 200:
                return True
        except Exception:
            time.sleep(0.25)
    return False


def main() -> int:
    run_id = uuid.uuid4().hex[:8].upper()
    email_user = f"phase8_u_{run_id.lower()}@example.com"
    email_other = f"phase8_o_{run_id.lower()}@example.com"
    email_admin = f"phase8_a_{run_id.lower()}@example.com"
    pw = f"MapTest!{run_id}"
    report_codes = [f"RC-M1-{run_id}", f"RC-M2-{run_id}", f"RC-M3-{run_id}", f"RC-M4-{run_id}"]

    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            "8005",
            "--log-level",
            "warning",
        ],
        cwd=str(BACKEND_DIR),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )

    failures: list[str] = []

    def check(label: str, condition: bool, detail: str = "") -> None:
        suffix = f" ({detail})" if detail else ""
        print(f"[{'PASS' if condition else 'FAIL'}] {label}{suffix}")
        if not condition:
            failures.append(label)

    try:
        if not wait_for_server():
            proc.terminate()
            try:
                _, stderr = proc.communicate(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                _, stderr = proc.communicate(timeout=5)
            print(f"[FAIL] uvicorn did not start on port 8005. stderr={stderr}")
            return 1

        print("=== RoadCare AI - Phase 8 Map & GPS API Verification ===")

        # 1. Unauthenticated blocked
        code, _ = request("/api/v1/map/locations")
        check("Unauthenticated GET /map/locations blocked (401)", code == 401, f"HTTP {code}")

        # 2. Create users
        _, reg_u = request("/api/v1/auth/register", "POST", {"full_name": "Map Citizen", "email": email_user, "password": pw})
        _, reg_o = request("/api/v1/auth/register", "POST", {"full_name": "Other Citizen", "email": email_other, "password": pw})
        _, reg_a = request("/api/v1/auth/register", "POST", {"full_name": "Map Admin", "email": email_admin, "password": pw})
        user_id = reg_u["user"]["id"]
        other_id = reg_o["user"]["id"]
        admin_id = reg_a["user"]["id"]
        user_token = reg_u["access_token"]

        with SessionLocal() as db:
            adm = db.get(User, admin_id)
            adm.role = "admin"
            db.commit()

        _, adm_login = request("/api/v1/auth/admin/login", "POST", {"email": email_admin, "password": pw})
        admin_token = adm_login["access_token"]

        # 3. Insert real test reports (2 geo-tagged for user, 1 NO-coords for user, 1 geo-tagged for other)
        with SessionLocal() as db:
            db.add_all(
                [
                    RoadReport(
                        report_code=report_codes[0],
                        user_id=user_id,
                        title="Main Road Pothole",
                        image_url="https://example.invalid/1.jpg",
                        latitude=Decimal("13.082680"),
                        longitude=Decimal("80.270718"),
                        gps_accuracy_meters=Decimal("12.50"),
                        location_source="gps",
                        status="submitted",
                    ),
                    RoadReport(
                        report_code=report_codes[1],
                        user_id=user_id,
                        title="Resolved Crack",
                        image_url="https://example.invalid/2.jpg",
                        latitude=Decimal("13.060422"),
                        longitude=Decimal("80.249583"),
                        location_source="gps",
                        status="resolved",
                    ),
                    RoadReport(
                        report_code=report_codes[2],
                        user_id=user_id,
                        title="No GPS Report",
                        image_url="https://example.invalid/3.jpg",
                        latitude=None,
                        longitude=None,
                        location_source="unavailable",
                        status="submitted",
                    ),
                    RoadReport(
                        report_code=report_codes[3],
                        user_id=other_id,
                        title="Other User Pothole",
                        image_url="https://example.invalid/4.jpg",
                        latitude=Decimal("12.971599"),
                        longitude=Decimal("77.594566"),
                        location_source="gps",
                        status="verified",
                    ),
                ]
            )
            db.commit()

        # 4. Citizen sees only their own geo-tagged reports + accurate no-coords count
        code, u_res = request("/api/v1/map/locations", token=user_token)
        u_codes = {i["report_code"] for i in u_res.get("items", [])}
        check(
            "Citizen sees ONLY own geo-tagged reports & excludes NULL GPS",
            code == 200
            and u_res.get("scope") == "user"
            and u_codes == {report_codes[0], report_codes[1]}
            and u_res.get("total_geo_tagged") == 2
            and u_res.get("total_without_coordinates") == 1,
            f"codes={sorted(u_codes)}, without_coords={u_res.get('total_without_coordinates')}",
        )

        # 5. Status filter for citizen
        code, f_res = request("/api/v1/map/locations?status=resolved", token=user_token)
        f_codes = [i["report_code"] for i in f_res.get("items", [])]
        check(
            "Status filter ?status=resolved returns only resolved geo-tagged report",
            code == 200 and f_codes == [report_codes[1]],
            f"codes={f_codes}",
        )

        # 6. Invalid status filter rejected (422)
        code, _ = request("/api/v1/map/locations?status=not_a_real_status", token=user_token)
        check("Invalid status filter rejected (422)", code == 422, f"HTTP {code}")

        # 7. Admin sees ALL geo-tagged reports across citizens (still excludes NULL GPS)
        code, a_res = request("/api/v1/map/locations", token=admin_token)
        a_codes = {i["report_code"] for i in a_res.get("items", [])}
        check(
            "Admin sees all geo-tagged reports across citizens",
            code == 200
            and a_res.get("scope") == "admin"
            and {report_codes[0], report_codes[1], report_codes[3]}.issubset(a_codes)
            and report_codes[2] not in a_codes,
            f"total_geo_tagged={a_res.get('total_geo_tagged')}",
        )

        # 8. Admin status filter
        code, af_res = request("/api/v1/map/locations?status=verified", token=admin_token)
        af_codes = [i["report_code"] for i in af_res.get("items", [])]
        check(
            "Admin ?status=verified sees other citizen's verified geo-tagged report",
            code == 200 and report_codes[3] in af_codes,
            f"codes={af_codes}",
        )

        # 9. Verify no sensitive reporter fields leaked
        serialized = json.dumps(a_res).lower()
        check(
            "Map response exposes no email, phone, or password hashes",
            "hashed_password" not in serialized and email_user not in serialized and email_other not in serialized,
        )

        if failures:
            print(f"\n[FAIL] Failed checks: {', '.join(failures)}")
            return 1

        print("\n[PASS] All Phase 8 Map & GPS API checks passed!")
        return 0
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()

        try:
            with SessionLocal() as db:
                db.execute(delete(RoadReport).where(RoadReport.report_code.in_(report_codes)))
                ids = list(db.scalars(select(User.id).where(User.email.in_([email_user, email_other, email_admin]))).all())
                if ids:
                    from app.models.admin_log import AdminLog
                    db.execute(delete(AdminLog).where(AdminLog.admin_id.in_(ids)))
                    db.execute(delete(User).where(User.id.in_(ids)))
                db.commit()
            print("[CLEANUP] Removed temporary users, admin logs, and test reports.")
        except Exception as exc:
            print(f"[WARN] Cleanup error: {type(exc).__name__}: {exc}")


if __name__ == "__main__":
    sys.exit(main())
