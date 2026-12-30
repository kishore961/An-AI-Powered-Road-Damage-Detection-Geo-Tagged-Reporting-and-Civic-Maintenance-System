"""Protected road image upload endpoints (/api/v1/uploads/*)."""

from typing import Literal

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile, status

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.models.user import User
from app.schemas.upload import ImageUploadResponse, UploadConfigResponse
from app.services.storage import (
    LOCAL_FALLBACK_NOTICE,
    store_validated_image,
    validate_uploaded_image,
)

router = APIRouter(prefix="/uploads", tags=["Image Uploads"])


@router.get(
    "/config",
    response_model=UploadConfigResponse,
    summary="Get upload limits and active storage provider",
)
def get_upload_config(
    _current_user: User = Depends(get_current_user),
) -> UploadConfigResponse:
    """Return safe upload settings without exposing any Cloudinary secrets."""
    settings = get_settings()
    configured = settings.is_cloudinary_configured
    return UploadConfigResponse(
        max_upload_size_mb=settings.max_upload_size_mb,
        max_upload_size_bytes=settings.max_upload_size_mb * 1024 * 1024,
        allowed_image_types=settings.allowed_image_types_list,
        storage_provider="cloudinary" if configured else "local",
        cloudinary_configured=configured,
        storage_notice=None if configured else LOCAL_FALLBACK_NOTICE,
    )


@router.post(
    "/image",
    response_model=ImageUploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload or capture a validated road image",
)
async def upload_road_image(
    request: Request,
    file: UploadFile = File(..., description="JPEG, PNG, or WebP road image"),
    source: Literal["upload", "camera"] = Form("upload"),
    _current_user: User = Depends(get_current_user),
) -> ImageUploadResponse:
    """Validate and store a road image via Cloudinary (if configured) or local dev fallback."""
    settings = get_settings()
    validated = await validate_uploaded_image(file, settings)
    stored = store_validated_image(validated, settings, str(request.base_url))

    return ImageUploadResponse(
        image_url=stored.image_url,
        image_public_id=stored.image_public_id,
        storage_provider=stored.storage_provider,
        original_filename=validated.original_filename,
        stored_filename=stored.stored_filename,
        mime_type=validated.detected_mime,
        file_size_bytes=validated.file_size_bytes,
        source=source,
        storage_notice=stored.storage_notice,
        uploaded_at=stored.uploaded_at,
    )
