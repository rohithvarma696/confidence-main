import shutil
from pathlib import Path

import aiofiles
from fastapi import HTTPException, UploadFile, status

from app.core.config import get_settings


async def save_upload_file(upload_file: UploadFile, destination: Path) -> int:
    settings = get_settings()
    max_size_bytes = settings.max_upload_mb * 1024 * 1024
    destination.parent.mkdir(parents=True, exist_ok=True)

    size = 0
    async with aiofiles.open(destination, "wb") as output:
        while chunk := await upload_file.read(1024 * 1024):
            size += len(chunk)
            if size > max_size_bytes:
                raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="File too large")
            await output.write(chunk)

    await upload_file.close()
    return size


def ensure_temp_dir(*parts: str) -> Path:
    base = Path(get_settings().temp_dir).joinpath(*parts)
    base.mkdir(parents=True, exist_ok=True)
    return base


def remove_path(path: Path) -> None:
    if path.is_dir():
        shutil.rmtree(path, ignore_errors=True)
    elif path.exists():
        path.unlink(missing_ok=True)

