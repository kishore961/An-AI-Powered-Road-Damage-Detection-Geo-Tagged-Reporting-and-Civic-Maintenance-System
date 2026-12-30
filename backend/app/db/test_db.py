"""Phase 2 Database Connectivity & Schema Verification Script.

Run from backend/:
    .\\.venv\\Scripts\\python.exe -m app.db.test_db
"""

import sys

from sqlalchemy import inspect

from app.core.config import ENV_FILE, get_settings

REQUIRED_TABLES = [
    "users",
    "road_reports",
    "damage_detections",
    "maintenance_records",
    "admin_logs",
]


def main() -> int:
    print("=== RoadCare AI - PostgreSQL Connectivity Check ===")
    print(f"ENV file: {ENV_FILE} (exists={ENV_FILE.exists()})")

    try:
        settings = get_settings()
    except Exception as exc:
        print(f"[FAIL] Could not load settings from backend/.env: {exc}")
        return 1

    # Mask password before displaying any part of the URL
    safe_db_info = settings.database_url.split("@")[-1] if "@" in settings.database_url else "(invalid format)"
    print(f"Target database: {safe_db_info}")

    try:
        from app.db.session import check_db_connection, engine
    except ImportError as exc:
        print(f"[FAIL] PostgreSQL driver could not be loaded: {exc}")
        print("\nTip (Windows Application Control):")
        print("  - After installing PostgreSQL, add its bin folder (e.g. C:\\Program Files\\PostgreSQL\\17\\bin) to PATH")
        print("    so psycopg can use the signed libpq.dll, OR switch DATABASE_URL driver to postgresql+pg8000://")
        return 1

    ok, detail = check_db_connection()
    if not ok:
        print(f"[FAIL] Database connection failed: {detail}")
        print("\nNext steps:")
        print("  1. Ensure PostgreSQL Server is installed and running on port 5432.")
        print("  2. Ensure database `roadcare_db` exists.")
        print("  3. Update YOUR_PASSWORD in backend/.env with your real postgres password.")
        return 1

    print(f"[PASS] Connected to PostgreSQL: {detail}")

    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names(schema="public"))

    missing = [t for t in REQUIRED_TABLES if t not in existing_tables]
    print("\n--- Required Table Verification ---")
    for table in REQUIRED_TABLES:
        if table in existing_tables:
            cols = inspector.get_columns(table, schema="public")
            fks = inspector.get_foreign_keys(table, schema="public")
            print(f"  [PASS] {table:<22} ({len(cols)} columns, {len(fks)} foreign keys)")
        else:
            print(f"  [MISSING] {table}")

    if missing:
        print(
            "\n[FAIL] Missing tables: "
            + ", ".join(missing)
            + "\nRun database/schema/001_init_schema.sql in pgAdmin 4 Query Tool."
        )
        return 2

    print("\n[PASS] All 5 required RoadCare AI tables exist and are accessible!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
