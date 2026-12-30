"""RoadCare AI - FastAPI Application Entry Point (Phase 3)."""

from contextlib import asynccontextmanager
import logging
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.v1.endpoints import health
from app.api.v1.router import api_v1_router
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.schemas.common import ApiInfoResponse
from app.services.storage import get_local_upload_dir

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("roadcare.api")


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None, None]:
    settings = get_settings()
    logger.info("Starting %s (%s mode)", settings.app_name, settings.app_env)
    yield
    logger.info("Shutting down %s", settings.app_name)


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    settings = get_settings()

    app = FastAPI(
        title=f"{settings.app_name} API",
        description=(
            "Backend REST API for RoadCare AI – AI-Powered Road Damage Detection, "
            "Geo-Tagged Reporting and Civic Maintenance System."
        ),
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    # CORS middleware for React frontend access
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Structured JSON error handling
    register_exception_handlers(app)

    # Root API metadata
    @app.get("/", response_model=ApiInfoResponse, tags=["Meta"], summary="Root API Info")
    def root() -> ApiInfoResponse:
        return ApiInfoResponse(
            name=settings.app_name,
            version="1.0.0",
            environment=settings.app_env,
            docs_url="/docs",
            api_prefix=settings.api_v1_prefix,
        )

    # Direct /health and /health/db endpoints
    app.include_router(health.router)

    # Versioned /api/v1 router
    app.include_router(api_v1_router, prefix=settings.api_v1_prefix)

    # Local dev fallback image serving (UUID-named validated JPEG/PNG/WebP only)
    upload_dir = get_local_upload_dir(settings)
    app.mount("/uploads", StaticFiles(directory=str(upload_dir)), name="uploads")

    return app


app = create_app()
