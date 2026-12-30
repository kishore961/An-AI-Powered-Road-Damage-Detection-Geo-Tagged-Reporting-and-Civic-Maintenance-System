"""Phase 4 end-to-end authentication & RBAC tests (stdlib only + SQLAlchemy).

Tests against a temporary uvicorn server on 127.0.0.1:8002 and live PostgreSQL
`roadcare_db`. Creates uniquely named temporary users and ALWAYS deletes them
(plus their admin_logs) in a finally block.

Never prints .env secrets, JWT tokens, or password hashes.

Run from backend/:
    .\\.venv\\Scripts\\python.exe tests\\test_phase4_auth.py
"""

import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jwt
from sqlalchemy import delete, select

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.models.admin_log import AdminLog
from app.models.user import User

BASE_URL = "http://127.0.0.1:8002"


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

    req = urllib.request.Request(
        f"{BASE_URL}{path}",
        data=data,
        method=method,
        headers=headers,
    )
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
    citizen_email = f"phase4_user_{run_id}@example.com"
    admin_email = f"phase4_admin_{run_id}@example.com"
    # Ephemeral random password for test accounts only (never reused anywhere)
    test_pw = f"TestRoad!{run_id}"
    created_emails = [citizen_email, admin_email]

    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            "8002",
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
        status_text = "PASS" if condition else "FAIL"
        suffix = f" ({detail})" if detail else ""
        print(f"[{status_text}] {label}{suffix}")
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
            print(f"[FAIL] uvicorn did not start on port 8002. stderr={stderr}")
            return 1

        print("=== RoadCare AI - Phase 4 Auth & RBAC Verification ===")

        # 1. Weak password rejected
        code, data = request(
            "/api/v1/auth/register",
            method="POST",
            body={
                "full_name": "Weak Pass",
                "email": f"weak_{run_id}@example.com",
                "password": "short",
            },
        )
        check("Weak password rejected (422)", code == 422 and data.get("error", {}).get("code") == "VALIDATION_ERROR", f"HTTP {code}")

        # 2. Register citizen (attempt role='admin' escalation -> must be forced to 'user')
        code, data = request(
            "/api/v1/auth/register",
            method="POST",
            body={
                "full_name": "Phase Four Citizen",
                "email": citizen_email.upper(),  # test lowercase normalization
                "password": test_pw,
                "city": "Chennai",
                "role": "admin",
            },
        )
        citizen_token = data.get("access_token", "")
        citizen_user = data.get("user", {})
        check(
            "Register citizen returns 201, forces role='user', hides hashed_password",
            code == 201
            and bool(citizen_token)
            and citizen_user.get("role") == "user"
            and citizen_user.get("email") == citizen_email
            and "hashed_password" not in citizen_user,
            f"HTTP {code}, role={citizen_user.get('role')}",
        )

        # 3. Verify Argon2id hash stored in PostgreSQL
        with SessionLocal() as db:
            row = db.scalar(select(User).where(User.email == citizen_email))
            is_argon2 = bool(row and row.hashed_password.startswith("$argon2"))
            check("Password stored as Argon2id hash in PostgreSQL", is_argon2, "prefix=$argon2" if is_argon2 else "unexpected")

        # 4. Duplicate registration rejected (409)
        code, data = request(
            "/api/v1/auth/register",
            method="POST",
            body={
                "full_name": "Duplicate Citizen",
                "email": citizen_email,
                "password": test_pw,
            },
        )
        check("Duplicate email rejected (409)", code == 409, f"HTTP {code}")

        # 5. Wrong password rejected (401)
        code, _ = request(
            "/api/v1/auth/login",
            method="POST",
            body={"email": citizen_email, "password": "WrongPassword123"},
        )
        check("Wrong password rejected on /login (401)", code == 401, f"HTTP {code}")

        # 6. Valid citizen login (200)
        code, data = request(
            "/api/v1/auth/login",
            method="POST",
            body={"email": citizen_email, "password": test_pw},
        )
        login_token = data.get("access_token", "")
        check("Valid citizen login (200)", code == 200 and bool(login_token), f"HTTP {code}")

        # 7. /me checks: valid, missing, tampered, expired
        code, me = request("/api/v1/auth/me", token=login_token)
        check("GET /auth/me with valid Bearer JWT (200)", code == 200 and me.get("email") == citizen_email, f"HTTP {code}")

        code, _ = request("/api/v1/auth/me")
        check("GET /auth/me without token (401)", code == 401, f"HTTP {code}")

        code, _ = request("/api/v1/auth/me", token=f"{login_token}tampered")
        check("GET /auth/me with tampered JWT (401)", code == 401, f"HTTP {code}")

        settings = get_settings()
        expired_jwt = jwt.encode(
            {
                "sub": str(citizen_user.get("id", 0)),
                "role": "user",
                "email": citizen_email,
                "type": "access",
                "iat": datetime.now(timezone.utc) - timedelta(hours=2),
                "exp": datetime.now(timezone.utc) - timedelta(hours=1),
            },
            settings.jwt_secret_key,
            algorithm=settings.jwt_algorithm,
        )
        code, _ = request("/api/v1/auth/me", token=expired_jwt)
        check("GET /auth/me with expired JWT (401)", code == 401, f"HTTP {code}")

        # 8. RBAC: citizen blocked from /admin/login and /admin/verify
        code, _ = request(
            "/api/v1/auth/admin/login",
            method="POST",
            body={"email": citizen_email, "password": test_pw},
        )
        check("Citizen blocked from /auth/admin/login (403)", code == 403, f"HTTP {code}")

        code, _ = request("/api/v1/auth/admin/verify", token=login_token)
        check("Citizen blocked from /auth/admin/verify (403)", code == 403, f"HTTP {code}")

        # 9. Admin login & RBAC verify + admin_logs audit entry
        code, data = request(
            "/api/v1/auth/register",
            method="POST",
            body={"full_name": "Phase Four Admin", "email": admin_email, "password": test_pw},
        )
        admin_id = data.get("user", {}).get("id")
        with SessionLocal() as db:
            admin_row = db.get(User, admin_id)
            admin_row.role = "admin"
            db.commit()

        code, data = request(
            "/api/v1/auth/admin/login",
            method="POST",
            body={"email": admin_email, "password": test_pw},
        )
        admin_token = data.get("access_token", "")
        check("Admin login succeeds (200)", code == 200 and data.get("user", {}).get("role") == "admin", f"HTTP {code}")

        code, admin_me = request("/api/v1/auth/admin/verify", token=admin_token)
        check("Admin allowed on /auth/admin/verify (200)", code == 200 and admin_me.get("email") == admin_email, f"HTTP {code}")

        with SessionLocal() as db:
            log_row = db.scalar(
                select(AdminLog).where(AdminLog.admin_id == admin_id, AdminLog.action == "ADMIN_LOGIN")
            )
            check("ADMIN_LOGIN recorded in admin_logs table", log_row is not None)

        # 10. Logout endpoint
        code, _ = request("/api/v1/auth/logout", method="POST", token=login_token)
        check("POST /auth/logout with valid JWT (200)", code == 200, f"HTTP {code}")

        # 11. Deactivated user rejected on login & /me
        with SessionLocal() as db:
            citizen_row = db.scalar(select(User).where(User.email == citizen_email))
            citizen_row.is_active = False
            db.commit()

        code, _ = request(
            "/api/v1/auth/login",
            method="POST",
            body={"email": citizen_email, "password": test_pw},
        )
        check("Deactivated user blocked on /login (403)", code == 403, f"HTTP {code}")

        code, _ = request("/api/v1/auth/me", token=login_token)
        check("Deactivated user blocked on /auth/me (403)", code == 403, f"HTTP {code}")

        if failures:
            print(f"\n[FAIL] Failed checks: {', '.join(failures)}")
            return 1

        print("\n[PASS] All Phase 4 Authentication & RBAC checks passed!")
        return 0
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()

        # Clean up temporary test users & admin_logs
        try:
            with SessionLocal() as db:
                ids = list(db.scalars(select(User.id).where(User.email.in_(created_emails))).all())
                if ids:
                    db.execute(delete(AdminLog).where(AdminLog.admin_id.in_(ids)))
                    db.execute(delete(User).where(User.id.in_(ids)))
                    db.commit()
                print(f"[CLEANUP] Removed {len(ids)} temporary test account(s) and related logs.")
        except Exception as exc:
            print(f"[WARN] Cleanup error: {type(exc).__name__}: {exc}")


if __name__ == "__main__":
    sys.exit(main())
