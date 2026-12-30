"""Phase 3 live API smoke test (uses stdlib only; no extra packages needed).

Starts uvicorn on 127.0.0.1:8001, verifies:
  - GET /docs (Swagger UI)
  - GET /openapi.json
  - GET /
  - GET /api/v1/
  - GET /health
  - GET /api/v1/health
  - GET /health/db (PostgreSQL + all 5 tables)
  - GET /api/v1/health/db
  - CORS header on OPTIONS /health from http://localhost:5173
  - Structured JSON error on GET /api/v1/does-not-exist (404)
Then stops the temporary uvicorn process cleanly.

Run from backend/:
    .\\.venv\\Scripts\\python.exe tests\\test_phase3_api.py
"""

import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
BASE_URL = "http://127.0.0.1:8001"


def request(path: str, method: str = "GET", headers: dict | None = None) -> tuple[int, dict, str]:
    req = urllib.request.Request(
        f"{BASE_URL}{path}",
        method=method,
        headers=headers or {},
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status, dict(resp.headers.items()), resp.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        return exc.code, dict(exc.headers.items()), exc.read().decode("utf-8")


def wait_for_server(timeout_seconds: float = 15.0) -> bool:
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        try:
            code, _, _ = request("/health")
            if code == 200:
                return True
        except Exception:
            time.sleep(0.25)
    return False


def main() -> int:
    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            "8001",
            "--log-level",
            "warning",
        ],
        cwd=str(BACKEND_DIR),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )

    failures: list[str] = []
    try:
        if not wait_for_server():
            proc.terminate()
            try:
                _, stderr = proc.communicate(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                _, stderr = proc.communicate(timeout=5)
            print(f"[FAIL] uvicorn did not become ready. stderr={stderr}")
            return 1

        print("=== RoadCare AI - Phase 3 Live API Verification ===")

        # 1. Swagger UI
        code, hdrs, body = request("/docs")
        ok = code == 200 and "swagger-ui" in body.lower()
        print(f"[{'PASS' if ok else 'FAIL'}] GET /docs -> HTTP {code}")
        if not ok:
            failures.append("GET /docs")

        # 2. OpenAPI JSON
        code, _, body = request("/openapi.json")
        schema = json.loads(body) if code == 200 else {}
        ok = code == 200 and "/health/db" in schema.get("paths", {})
        print(f"[{'PASS' if ok else 'FAIL'}] GET /openapi.json -> HTTP {code}, paths={sorted(schema.get('paths', {}).keys())}")
        if not ok:
            failures.append("GET /openapi.json")

        # 3. Root & /api/v1/
        for path in ("/", "/api/v1/", "/health", "/api/v1/health"):
            code, _, body = request(path)
            ok = code == 200
            print(f"[{'PASS' if ok else 'FAIL'}] GET {path} -> HTTP {code} {body}")
            if not ok:
                failures.append(f"GET {path}")

        # 4. DB health endpoints
        for path in ("/health/db", "/api/v1/health/db"):
            code, _, body = request(path)
            data = json.loads(body) if body.startswith("{") else {}
            ok = (
                code == 200
                and data.get("connected") is True
                and data.get("status") == "ok"
                and len(data.get("required_tables_present", [])) == 5
                and data.get("missing_tables") == []
            )
            print(f"[{'PASS' if ok else 'FAIL'}] GET {path} -> HTTP {code} {body}")
            if not ok:
                failures.append(f"GET {path}")

        # 5. CORS preflight
        code, hdrs, _ = request(
            "/health",
            method="OPTIONS",
            headers={
                "Origin": "http://localhost:5173",
                "Access-Control-Request-Method": "GET",
            },
        )
        allow_origin = {k.lower(): v for k, v in hdrs.items()}.get("access-control-allow-origin")
        ok = code == 200 and allow_origin == "http://localhost:5173"
        print(f"[{'PASS' if ok else 'FAIL'}] OPTIONS /health (CORS) -> HTTP {code}, allow-origin={allow_origin}")
        if not ok:
            failures.append("CORS preflight")

        # 6. Structured 404 error
        code, _, body = request("/api/v1/does-not-exist")
        data = json.loads(body) if body.startswith("{") else {}
        ok = (
            code == 404
            and data.get("success") is False
            and data.get("error", {}).get("code") == "HTTP_404"
        )
        print(f"[{'PASS' if ok else 'FAIL'}] GET /api/v1/does-not-exist (404 handler) -> HTTP {code} {body}")
        if not ok:
            failures.append("Structured 404 handler")

        if failures:
            print(f"\n[FAIL] Failed checks: {', '.join(failures)}")
            return 1

        print("\n[PASS] All Phase 3 FastAPI checks passed!")
        return 0
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


if __name__ == "__main__":
    sys.exit(main())
