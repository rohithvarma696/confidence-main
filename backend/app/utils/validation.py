from pathlib import Path

from fastapi import HTTPException, UploadFile, status

from app.core.config import get_settings


def validate_video_upload(upload_file: UploadFile) -> None:
    settings = get_settings()
    suffix = Path(upload_file.filename or "").suffix.lower()
    if not suffix or suffix not in settings.allowed_video_extensions:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported video extension")

    if not upload_file.content_type or not upload_file.content_type.startswith("video/"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported file content type")

