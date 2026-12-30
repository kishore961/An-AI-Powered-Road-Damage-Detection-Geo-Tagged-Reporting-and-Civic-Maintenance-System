"""Secure image validation and storage service (Cloudinary + local dev fallback).

Security layers applied to every upload:
  1. Declared Content-Type must be in `settings.allowed_image_types_list`.
  2. Streamed byte-size check enforces non-empty files <= `max_upload_size_mb`.
  3. Magic-byte signature check confirms real JPEG, PNG, or WebP content and
     ensures declared MIME matches the real bytes (prevents spoofed extensions).
  4. Server-generated UUID filename prevents path traversal and overwriting.

Honesty guarantee:
  - When Cloudinary credentials are NOT configured in backend/.env, files are
    stored in `backend/uploads/` and explicitly reported as
    `storage_provider="local"` with a `storage_notice`.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
import logging
from pathlib import Path
from typing import Optional
import uuid

from fastapi import HTTPException, UploadFile, status

from app.core.config import BACKEND_DIR, Settings

logger = logging.getLogger("roadcare.storage")

MIME_TO_EXT = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}

LOCAL_FALLBACK_NOTICE = (
    "Cloudinary credentials are not configured in backend/.env. "
    "Image was saved to local development fallback storage (backend/uploads/) — "
    "NOT uploaded to Cloudinary."
)


@dataclass
class ValidatedImage:
    content: bytes
    detected_mime: str
    extension: str
    original_filename: str
    file_size_bytes: int


@dataclass
class StoredImage:
    image_url: str
    image_public_id: Optional[str]
    storage_provider: str  # "cloudinary" or "local"
    stored_filename: Optional[str]
    storage_notice: Optional[str]
    uploaded_at: datetime


def get_local_upload_dir(settings: Settings) -> Path:
    """Resolve and create the local fallback uploads directory safely."""
    upload_dir = (BACKEND_DIR / settings.local_upload_dir).resolve()
    upload_dir.mkdir(parents=True, exist_ok=True)
    return upload_dir


def detect_image_mime(data: bytes) -> Optional[str]:
    """Detect JPEG, PNG, or WebP purely from magic bytes."""
    if len(data) >= 3 and data[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if len(data) >= 8 and data[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


def _sanitize_original_filename(filename: Optional[str], fallback_ext: str) -> str:
    if not filename:
        return f"road_image{fallback_ext}"
    # Strip any directory segments (Windows or POSIX)
    base = Path(filename.replace("\\", "/")).name.strip()
    return base[:200] if base else f"road_image{fallback_ext}"


async def validate_uploaded_image(file: UploadFile, settings: Settings) -> ValidatedImage:
    """Validate uploaded image type, byte size, and real magic-byte signature."""
    declared_mime = (file.content_type or "").strip().lower()
    allowed_types = settings.allowed_image_types_list
    if declared_mime not in allowed_types:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=(
                f"Unsupported image type '{declared_mime or 'unknown'}'. "
                f"Allowed types: {', '.join(allowed_types)}."
            ),
        )

    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    # Read at most max_bytes + 1 so oversized payloads are rejected cleanly
    content = await file.read(max_bytes + 1)
    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds the maximum allowed size of {settings.max_upload_size_mb} MB.",
        )

    detected_mime = detect_image_mime(content)
    if detected_mime is None or detected_mime not in allowed_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File content is not a valid JPEG, PNG, or WebP image.",
        )
    if detected_mime != declared_mime:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Image content ({detected_mime}) does not match declared "
                f"Content-Type ({declared_mime})."
            ),
        )

    ext = MIME_TO_EXT[detected_mime]
    safe_orig = _sanitize_original_filename(file.filename, ext)
    return ValidatedImage(
        content=content,
        detected_mime=detected_mime,
        extension=ext,
        original_filename=safe_orig,
        file_size_bytes=len(content),
    )


def _upload_to_cloudinary(image: ValidatedImage, settings: Settings) -> StoredImage:
    """Upload validated bytes to Cloudinary (never logs credentials)."""
    import cloudinary
    import cloudinary.uploader

    cloudinary.config(
        cloud_name=settings.cloudinary_cloud_name,
        api_key=settings.cloudinary_api_key,
        api_secret=settings.cloudinary_api_secret,
        secure=True,
    )

    public_stem = f"road_{uuid.uuid4().hex}"
    try:
        result = cloudinary.uploader.upload(
            image.content,
            folder=settings.cloudinary_folder,
            public_id=public_stem,
            resource_type="image",
            overwrite=False,
        )
    except Exception as exc:
        logger.error("Cloudinary upload failed: %s", type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to upload image to Cloudinary. Check Cloudinary credentials and network.",
        ) from exc

    secure_url = result.get("secure_url")
    public_id = result.get("public_id")
    if not secure_url:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Cloudinary did not return a secure image URL.",
        )

    return StoredImage(
        image_url=secure_url,
        image_public_id=public_id,
        storage_provider="cloudinary",
        stored_filename=None,
        storage_notice=None,
        uploaded_at=datetime.now(timezone.utc),
    )


def _save_to_local_fallback(
    image: ValidatedImage,
    settings: Settings,
    base_url: str,
) -> StoredImage:
    """Save validated image bytes to backend/uploads/ for local development."""
    upload_dir = get_local_upload_dir(settings)
    stored_name = f"road_{uuid.uuid4().hex}{image.extension}"
    target_path = (upload_dir / stored_name).resolve()

    # Defense-in-depth: confirm target stays inside uploads directory
    if target_path.parent != upload_dir:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid storage path.",
        )

    target_path.write_bytes(image.content)
    clean_base = base_url.rstrip("/")
    return StoredImage(
        image_url=f"{clean_base}/uploads/{stored_name}",
        image_public_id=None,
        storage_provider="local",
        stored_filename=stored_name,
        storage_notice=LOCAL_FALLBACK_NOTICE,
        uploaded_at=datetime.now(timezone.utc),
    )


def store_validated_image(
    image: ValidatedImage,
    settings: Settings,
    base_url: str,
) -> StoredImage:
    """Upload to Cloudinary when configured, or clearly use local dev fallback."""
    if settings.is_cloudinary_configured:
        return _upload_to_cloudinary(image, settings)
    return _save_to_local_fallback(image, settings, base_url)
