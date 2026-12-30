"""Pydantic schemas for image upload configuration and responses."""

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel


class UploadConfigResponse(BaseModel):
    """Public upload rules & active storage provider (never exposes secrets)."""

    max_upload_size_mb: int
    max_upload_size_bytes: int
    allowed_image_types: list[str]
    storage_provider: Literal["cloudinary", "local"]
    cloudinary_configured: bool
    storage_notice: Optional[str] = None


class ImageUploadResponse(BaseModel):
    """Result returned after validating and storing an uploaded/captured road image."""

    image_url: str
    image_public_id: Optional[str] = None
    storage_provider: Literal["cloudinary", "local"]
    original_filename: str
    stored_filename: Optional[str] = None
    mime_type: str
    file_size_bytes: int
    source: Literal["upload", "camera"]
    storage_notice: Optional[str] = None
    uploaded_at: datetime
