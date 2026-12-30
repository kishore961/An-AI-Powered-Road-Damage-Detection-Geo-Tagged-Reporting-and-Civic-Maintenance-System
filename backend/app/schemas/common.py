"""Common response schemas shared across API endpoints."""

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel


class ErrorDetail(BaseModel):
    """Structured error body returned for all handled API errors."""

    code: str
    message: str
    details: Optional[Any] = None


class ErrorResponse(BaseModel):
    """Standard error response envelope."""

    success: bool = False
    error: ErrorDetail
    path: str
    timestamp: datetime


class ApiInfoResponse(BaseModel):
    """Basic API metadata returned at root and /api/v1."""

    name: str
    version: str
    environment: str
    docs_url: str
    api_prefix: str


class HealthResponse(BaseModel):
    """Liveness check response."""

    status: str
    service: str
    environment: str
    timestamp: datetime


class DatabaseHealthResponse(BaseModel):
    """Database readiness check response (never exposes credentials)."""

    status: str
    database: str
    connected: bool
    server_info: Optional[str] = None
    required_tables_present: Optional[list[str]] = None
    missing_tables: Optional[list[str]] = None
    timestamp: datetime
