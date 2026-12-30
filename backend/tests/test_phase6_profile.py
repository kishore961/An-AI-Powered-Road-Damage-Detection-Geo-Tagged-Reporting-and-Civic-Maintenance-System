"""Phase 6 focused tests: user profile updates, anti-escalation, isolation, dashboard data.

Starts an ephemeral uvicorn server on 127.0.0.1:8003 and uses live PostgreSQL
`roadcare_db`. Creates temporary users and reports, then ALWAYS deletes them in
a finally block. Never prints .env secrets, tokens, or password hashes.

Run from backend/:
    .\\.venv\\Scripts\\python.exe tests\\test_phase6_profile.py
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
from app.models.road_report import RoadReport
from app.models.user import User

BASE_URL = "http://127.0.0.1:8003"


def request(
    path: str,
    method: str = "GET",
    body: dict | None = None,
    token: str | None = None,
) -> tuple[int, dict]:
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
            raw = resp.read().decode("utf-8")
            return resp.status, json.loads(raw) if raw else {}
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
    run_id = uuid.uuid4().hex[:10]
    email_a = f"phase6_a_{run_id}@example.com"
    email_b = f"phase6_b_{run_id}@example.com"
    pw_a = f"RoadA!{run_id}"
    pw_a_new = f"RoadA2!{run_id}"
    pw_b = f"RoadB!{run_id}"
    code_a = f"RC-T6A-{run_id[:6].upper()}"
    code_b = f"RC-T6B-{run_id[:6].upper()}"

    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            "8003",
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
            print(f"[FAIL] uvicorn did not start on port 8003. stderr={stderr}")
            return 1

        print("=== RoadCare AI - Phase 6 Profile & Dashboard Verification ===")

        # 1. Unauthenticated requests blocked (401)
        for path, method in (
            ("/api/v1/users/me", "GET"),
            ("/api/v1/users/me", "PUT"),
            ("/api/v1/users/me/change-password", "POST"),
            ("/api/v1/users/me/dashboard", "GET"),
        ):
            code, _ = request(path, method=method, body={} if method != "GET" else None)
            check(f"Unauthenticated {method} {path} blocked (401)", code == 401, f"HTTP {code}")

        # 2. Register User A & User B
        code, reg_a = request(
            "/api/v1/auth/register",
            method="POST",
            body={"full_name": "Citizen Alpha", "email": email_a, "password": pw_a},
        )
        token_a = reg_a.get("access_token", "")
        id_a = reg_a.get("user", {}).get("id")
        check("Register User A (201)", code == 201 and bool(token_a), f"HTTP {code}")

        code, reg_b = request(
            "/api/v1/auth/register",
            method="POST",
            body={"full_name": "Citizen Beta", "email": email_b, "password": pw_b},
        )
        token_b = reg_b.get("access_token", "")
        id_b = reg_b.get("user", {}).get("id")
        check("Register User B (201)", code == 201 and bool(token_b), f"HTTP {code}")

        # 3. GET /users/me returns own profile without hashed_password
        code, me_a = request("/api/v1/users/me", token=token_a)
        check(
            "GET /users/me returns User A profile safely",
            code == 200 and me_a.get("email") == email_a and "hashed_password" not in me_a,
            f"HTTP {code}",
        )

        # 4. Update allowed profile fields
        code, upd = request(
            "/api/v1/users/me",
            method="PUT",
            token=token_a,
            body={
                "full_name": "Citizen Alpha Updated",
                "phone": "9876543210",
                "address": "12 Anna Salai",
                "city": "Chennai",
            },
        )
        check(
            "PUT /users/me updates allowed fields (200)",
            code == 200
            and upd.get("full_name") == "Citizen Alpha Updated"
            and upd.get("phone") == "9876543210"
            and upd.get("address") == "12 Anna Salai"
            and upd.get("city") == "Chennai"
            and upd.get("role") == "user",
            f"HTTP {code}",
        )

        # 5. Forbidden field escalation attempts rejected (422)
        for bad_payload, label in (
            ({"role": "admin"}, "role escalation"),
            ({"is_active": False}, "is_active tampering"),
            ({"email": "hijack@example.com"}, "email change"),
            ({"id": id_b}, "id tampering"),
        ):
            code, _ = request("/api/v1/users/me", method="PUT", token=token_a, body=bad_payload)
            check(f"PUT /users/me rejects {label} (422)", code == 422, f"HTTP {code}")

        # 6. Confirm User A cannot read User B by ID (no IDOR endpoint)
        code, _ = request(f"/api/v1/users/{id_b}", token=token_a)
        check("GET /users/{other_id} not exposed (404)", code == 404, f"HTTP {code}")

        # 7. Dashboard empty state (0 reports, 100% profile completion)
        code, dash_empty = request("/api/v1/users/me/dashboard", token=token_a)
        check(
            "Dashboard empty state returns real zeros & 100% profile completion",
            code == 200
            and dash_empty.get("total_reports") == 0
            and dash_empty.get("recent_reports") == []
            and dash_empty.get("profile_completion_percent") == 100
            and dash_empty.get("missing_profile_fields") == [],
            f"HTTP {code}, pct={dash_empty.get('profile_completion_percent')}",
        )

        # 8. Cross-user data isolation with real PostgreSQL road_reports rows
        with SessionLocal() as db:
            db.add(
                RoadReport(
                    report_code=code_a,
                    user_id=id_a,
                    title="Alpha Pothole Report",
                    image_url="https://example.invalid/a.jpg",
                    status="submitted",
                    overall_severity="unknown",
                    ai_status="pending",
                )
            )
            db.add(
                RoadReport(
                    report_code=code_b,
                    user_id=id_b,
                    title="Beta Crack Report",
                    image_url="https://example.invalid/b.jpg",
                    status="resolved",
                    overall_severity="unknown",
                    ai_status="pending",
                )
            )
            db.commit()

        code, dash_a = request("/api/v1/users/me/dashboard", token=token_a)
        codes_a = [r.get("report_code") for r in dash_a.get("recent_reports", [])]
        check(
            "User A dashboard shows ONLY User A's report (data isolation)",
            code == 200
            and dash_a.get("total_reports") == 1
            and dash_a.get("active_reports") == 1
            and dash_a.get("resolved_reports") == 0
            and codes_a == [code_a],
            f"codes={codes_a}",
        )

        code, dash_b = request("/api/v1/users/me/dashboard", token=token_b)
        codes_b = [r.get("report_code") for r in dash_b.get("recent_reports", [])]
        check(
            "User B dashboard shows ONLY User B's report (data isolation)",
            code == 200
            and dash_b.get("total_reports") == 1
            and dash_b.get("active_reports") == 0
            and dash_b.get("resolved_reports") == 1
            and codes_b == [code_b],
            f"codes={codes_b}",
        )

        # 9. Change password checks
        code, _ = request(
            "/api/v1/users/me/change-password",
            method="POST",
            token=token_a,
            body={"current_password": "WrongPassword9", "new_password": pw_a_new},
        )
        check("Change password rejects wrong current password (400)", code == 400, f"HTTP {code}")

        code, _ = request(
            "/api/v1/users/me/change-password",
            method="POST",
            token=token_a,
            body={"current_password": pw_a, "new_password": pw_a},
        )
        check("Change password rejects reusing same password (422)", code == 422, f"HTTP {code}")

        code, _ = request(
            "/api/v1/users/me/change-password",
            method="POST",
            token=token_a,
            body={"current_password": pw_a, "new_password": pw_a_new},
        )
        check("Change password succeeds (200)", code == 200, f"HTTP {code}")

        code, _ = request("/api/v1/auth/login", method="POST", body={"email": email_a, "password": pw_a})
        check("Old password no longer works after change (401)", code == 401, f"HTTP {code}")

        code, _ = request("/api/v1/auth/login", method="POST", body={"email": email_a, "password": pw_a_new})
        check("New password logs in cleanly (200)", code == 200, f"HTTP {code}")

        if failures:
            print(f"\n[FAIL] Failed checks: {', '.join(failures)}")
            return 1

        print("\n[PASS] All Phase 6 Profile & Dashboard checks passed!")
        return 0
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()

        try:
            with SessionLocal() as db:
                db.execute(delete(RoadReport).where(RoadReport.report_code.in_([code_a, code_b])))
                user_ids = list(db.scalars(select(User.id).where(User.email.in_([email_a, email_b]))).all())
                if user_ids:
                    db.execute(delete(User).where(User.id.in_(user_ids)))
                db.commit()
                print(f"[CLEANUP] Removed {len(user_ids)} temporary user(s) and test reports.")
        except Exception as exc:
            print(f"[WARN] Cleanup error: {type(exc).__name__}: {exc}")


if __name__ == "__main__":
    sys.exit(main())
