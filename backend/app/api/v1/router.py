"""Versioned API router mounted at /api/v1."""

from fastapi import APIRouter

from app.api.v1.endpoints import (
    admin,
    analytics,
    auth,
    detections,
    health,
    map as map_endpoints,
    reports,
    uploads,
    users,
)
from app.core.config import get_settings
from app.schemas.common import ApiInfoResponse

api_v1_router = APIRouter()


@api_v1_router.get("/", response_model=ApiInfoResponse, tags=["Meta"], summary="API v1 Info")
def api_v1_info() -> ApiInfoResponse:
    """Return metadata for the versioned v1 REST API."""
    settings = get_settings()
    return ApiInfoResponse(
        name=settings.app_name,
        version="1.0.0",
        environment=settings.app_env,
        docs_url="/docs",
        api_prefix=settings.api_v1_prefix,
    )


# Health endpoints under /api/v1/health and /api/v1/health/db
api_v1_router.include_router(health.router)

# Authentication & RBAC endpoints under /api/v1/auth/*
api_v1_router.include_router(auth.router)

# Self-service user profile & dashboard endpoints under /api/v1/users/me/*
api_v1_router.include_router(users.router)

# Protected road image upload endpoints under /api/v1/uploads/*
api_v1_router.include_router(uploads.router)

# Geo-tagged OpenStreetMap locations under /api/v1/map/*
api_v1_router.include_router(map_endpoints.router)

# OpenCV + YOLOv8 AI detection & admin monitoring under /api/v1/ai/*
api_v1_router.include_router(detections.router)

# Citizen complaint submission & tracking under /api/v1/reports/*
api_v1_router.include_router(reports.router)

# Admin management, maintenance CRUD, and immutable audit logs under /api/v1/admin/*
api_v1_router.include_router(admin.router)

# Admin analytics & CSV export under /api/v1/admin/analytics/*
api_v1_router.include_router(analytics.router)
