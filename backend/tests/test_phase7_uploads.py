"""Phase 7 focused tests: secure image upload validation, auth, and storage fallback.

Uses an ephemeral uvicorn server on 127.0.0.1:8004 and live PostgreSQL `roadcare_db`.
Creates a temporary test user and cleans up both the user and any test images saved
in `backend/uploads/`. Never prints .env secrets or tokens.

Run from backend/:
    .\\.venv\\Scripts\\python.exe tests\\test_phase7_uploads.py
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
from app.models.user import User

BASE_URL = "http://127.0.0.1:8004"

# Minimal valid 1x1 PNG (67 bytes)
VALID_1X1_PNG = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
    b"\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\xcf\xc0"
    b"\x00\x00\x03\x01\x01\x00\x18\xdd\x8d\xb0\x00\x00\x00\x00IEND\xaeB`\x82"
)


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


def multipart_upload(
    filename: str,
    content_type: str,
    file_bytes: bytes,
    source: str = "upload",
    token: str | None = None,
) -> tuple[int, dict]:
    boundary = f"----RoadCareBoundary{uuid.uuid4().hex}"
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="source"\r\n\r\n'
        f"{source}\r\n"
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'
        f"Content-Type: {content_type}\r\n\r\n"
    ).encode("utf-8") + file_bytes + f"\r\n--{boundary}--\r\n".encode("utf-8")

    headers = {"Content-Type": f"multipart/form-data; boundary={boundary}"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = urllib.request.Request(f"{BASE_URL}/api/v1/uploads/image", data=body, method="POST", headers=headers)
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
    run_id = uuid.uuid4().hex[:10]
    email = f"phase7_{run_id}@example.com"
    pw = f"Upload!{run_id}"
    stored_files: list[str] = []

    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            "8004",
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
            print(f"[FAIL] uvicorn did not start on port 8004. stderr={stderr}")
            return 1

        print("=== RoadCare AI - Phase 7 Upload & Camera API Verification ===")

        # 1. Unauthenticated blocked
        code, _ = json_request("/api/v1/uploads/config")
        check("Unauthenticated GET /uploads/config blocked (401)", code == 401, f"HTTP {code}")
        code, _ = multipart_upload("test.png", "image/png", VALID_1X1_PNG)
        check("Unauthenticated POST /uploads/image blocked (401)", code == 401, f"HTTP {code}")

        # 2. Register temp user
        code, reg = json_request(
            "/api/v1/auth/register",
            method="POST",
            body={"full_name": "Phase Seven User", "email": email, "password": pw},
        )
        token = reg.get("access_token", "")
        check("Register temp user (201)", code == 201 and bool(token), f"HTTP {code}")

        # 3. Upload config (no secrets leaked)
        code, cfg = json_request("/api/v1/uploads/config", token=token)
        check(
            "GET /uploads/config reports honest provider without secrets",
            code == 200
            and cfg.get("storage_provider") in ("local", "cloudinary")
            and "api_secret" not in json.dumps(cfg).lower()
            and "api_key" not in json.dumps(cfg).lower(),
            f"provider={cfg.get('storage_provider')}",
        )

        # 4. Reject unsupported MIME type (SVG/HTML script)
        code, _ = multipart_upload("evil.svg", "image/svg+xml", b"<svg></svg>", token=token)
        check("Reject unsupported SVG MIME type (415)", code == 415, f"HTTP {code}")

        # 5. Reject spoofed image bytes (text disguised as JPEG)
        code, _ = multipart_upload("fake.jpg", "image/jpeg", b"NOT_A_REAL_JPEG", token=token)
        check("Reject spoofed JPEG magic bytes (400)", code == 400, f"HTTP {code}")

        # 6. Reject MIME/content mismatch (PNG bytes claiming to be JPEG)
        code, _ = multipart_upload("mismatch.jpg", "image/jpeg", VALID_1X1_PNG, token=token)
        check("Reject PNG bytes claiming image/jpeg (400)", code == 400, f"HTTP {code}")

        # 7. Reject empty file
        code, _ = multipart_upload("empty.png", "image/png", b"", token=token)
        check("Reject empty 0-byte upload (400)", code == 400, f"HTTP {code}")

        # 8. Reject oversized file (> max_upload_size_mb)
        oversized = VALID_1X1_PNG + (b"\x00" * (10 * 1024 * 1024 + 100))
        code, _ = multipart_upload("huge.png", "image/png", oversized, token=token)
        check("Reject oversized >10 MB image (413)", code == 413, f"HTTP {code}")

        # 9. Valid PNG upload (source='upload') + path-traversal filename sanitized
        code, res = multipart_upload("../../road_test.png", "image/png", VALID_1X1_PNG, source="upload", token=token)
        if res.get("stored_filename"):
            stored_files.append(res["stored_filename"])
        check(
            "Valid PNG upload succeeds (201) & sanitizes filename",
            code == 201
            and res.get("original_filename") == "road_test.png"
            and res.get("mime_type") == "image/png"
            and res.get("source") == "upload"
            and (res.get("storage_provider") == "cloudinary" or bool(res.get("storage_notice"))),
            f"HTTP {code}, provider={res.get('storage_provider')}",
        )

        # 10. Valid camera capture upload (source='camera')
        code, cam = multipart_upload("road_capture.png", "image/png", VALID_1X1_PNG, source="camera", token=token)
        if cam.get("stored_filename"):
            stored_files.append(cam["stored_filename"])
        check(
            "Valid camera upload succeeds (201, source='camera')",
            code == 201 and cam.get("source") == "camera",
            f"HTTP {code}",
        )

        # 11. Local fallback static preview URL returns HTTP 200
        if res.get("storage_provider") == "local" and res.get("image_url"):
            with urllib.request.urlopen(res["image_url"], timeout=10) as img_resp:
                img_bytes = img_resp.read()
                check(
                    "Local fallback preview URL serves exact image bytes (200)",
                    img_resp.status == 200 and img_bytes == VALID_1X1_PNG,
                    f"HTTP {img_resp.status}, bytes={len(img_bytes)}",
                )

        if failures:
            print(f"\n[FAIL] Failed checks: {', '.join(failures)}")
            return 1

        print("\n[PASS] All Phase 7 Image Upload & Camera API checks passed!")
        return 0
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()

        for fname in stored_files:
            fpath = UPLOADS_DIR / fname
            if fpath.exists():
                fpath.unlink()

        try:
            with SessionLocal() as db:
                ids = list(db.scalars(select(User.id).where(User.email == email)).all())
                if ids:
                    db.execute(delete(User).where(User.id.in_(ids)))
                    db.commit()
            print(f"[CLEANUP] Removed temp user and {len(stored_files)} temp upload file(s).")
        except Exception as exc:
            print(f"[WARN] Cleanup error: {type(exc).__name__}: {exc}")


if __name__ == "__main__":
    sys.exit(main())
