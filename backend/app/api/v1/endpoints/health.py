"""Health check endpoints for liveness and PostgreSQL readiness."""

from datetime import datetime, timezone

from fastapi import APIRouter, Response, status
from sqlalchemy import inspect

from app.core.config import get_settings
from app.db.session import check_db_connection, engine
from app.schemas.common import DatabaseHealthResponse, HealthResponse

router = APIRouter(tags=["Health"])

REQUIRED_TABLES = (
    "users",
    "road_reports",
    "damage_detections",
    "maintenance_records",
    "admin_logs",
)


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="API Liveness Check",
)
def health_check() -> HealthResponse:
    """Confirm the FastAPI server is running."""
    settings = get_settings()
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        environment=settings.app_env,
        timestamp=datetime.now(timezone.utc),
    )


@router.get(
    "/health/db",
    response_model=DatabaseHealthResponse,
    summary="PostgreSQL Readiness Check",
)
def database_health_check(response: Response) -> DatabaseHealthResponse:
    """Verify live PostgreSQL connectivity and presence of all 5 required tables.

    Never returns credentials or the raw DATABASE_URL.
    """
    settings = get_settings()
    db_target = (
        settings.database_url.split("@")[-1]
        if "@" in settings.database_url
        else "configured-database"
    )
    now = datetime.now(timezone.utc)

    ok, detail = check_db_connection()
    if not ok:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return DatabaseHealthResponse(
            status="degraded",
            database=db_target,
            connected=False,
            server_info=None,
            required_tables_present=[],
            missing_tables=list(REQUIRED_TABLES),
            timestamp=now,
        )

    inspector = inspect(engine)
    existing = set(inspector.get_table_names(schema="public"))
    present = [t for t in REQUIRED_TABLES if t in existing]
    missing = [t for t in REQUIRED_TABLES if t not in existing]

    if missing:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return DatabaseHealthResponse(
        status="ok" if not missing else "degraded",
        database=db_target,
        connected=True,
        server_info=detail,
        required_tables_present=present,
        missing_tables=missing,
        timestamp=now,
    )
