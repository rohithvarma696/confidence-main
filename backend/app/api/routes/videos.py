import asyncio
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile, status
from slowapi import Limiter
from slowapi.util import get_remote_address
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_user, get_db
from app.core.config import get_settings
from app.models.analysis_result import AnalysisResult
from app.models.enums import AnalysisStatus, VideoStatus
from app.models.user import User
from app.models.video import Video
from app.schemas.analysis import AnalysisResultRead
from app.schemas.video import AnalyzeVideoRequest, AnalyzeVideoResponse, VideoUploadResponse
from app.services.storage import S3StorageService, get_storage_service
from app.tasks.analyze_video import analyze_video_task
from app.utils.files import ensure_temp_dir, remove_path, save_upload_file
from app.utils.validation import validate_video_upload

router = APIRouter()
limiter = Limiter(key_func=get_remote_address)


@router.post("/upload_video", response_model=VideoUploadResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit(get_settings().upload_rate_limit)
async def upload_video(
    request: Request,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    storage: S3StorageService = Depends(get_storage_service),
) -> VideoUploadResponse:
    validate_video_upload(file)

    suffix = Path(file.filename or "upload.mp4").suffix.lower()
    upload_dir = ensure_temp_dir("uploads")
    temp_path = upload_dir / f"{uuid4()}{suffix}"
    try:
        size = await save_upload_file(file, temp_path)
        video_id = uuid4()
        storage_key = f"users/{current_user.id}/videos/{video_id}{suffix}"
        await asyncio.to_thread(storage.upload_file, temp_path, storage_key, file.content_type or "video/mp4")

        video = Video(
            id=video_id,
            user_id=current_user.id,
            original_filename=file.filename or f"speech{suffix}",
            mime_type=file.content_type or "video/mp4",
            storage_key=storage_key,
            status=VideoStatus.uploaded,
            size_bytes=size,
            metadata_json={"source": "upload"},
        )
        db.add(video)
        await db.commit()
        await db.refresh(video)
        return VideoUploadResponse(video=video)
    finally:
        remove_path(temp_path)


@router.post("/analyze_video", response_model=AnalyzeVideoResponse, status_code=status.HTTP_202_ACCEPTED)
@limiter.limit(get_settings().analysis_rate_limit)
async def analyze_video(
    request: Request,
    payload: AnalyzeVideoRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AnalyzeVideoResponse:
    result = await db.execute(select(Video).where(Video.id == payload.video_id, Video.user_id == current_user.id))
    video = result.scalar_one_or_none()
    if video is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Video not found")

    analysis = AnalysisResult(user_id=current_user.id, video_id=video.id, status=AnalysisStatus.queued, progress=0.01)
    video.status = VideoStatus.queued
    db.add(analysis)
    await db.commit()
    await db.refresh(analysis)

    task = analyze_video_task.delay(str(analysis.id))
    analysis.task_id = task.id
    await db.commit()
    await db.refresh(analysis)

    return AnalyzeVideoResponse(
        analysis_id=analysis.id,
        video_id=analysis.video_id,
        task_id=analysis.task_id or task.id,
        status=analysis.status,
    )


@router.get("/analysis_result/{analysis_id}", response_model=AnalysisResultRead)
async def get_analysis_result(
    analysis_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AnalysisResultRead:
    result = await db.execute(
        select(AnalysisResult)
        .options(selectinload(AnalysisResult.video))
        .where(AnalysisResult.id == analysis_id, AnalysisResult.user_id == current_user.id)
    )
    analysis = result.scalar_one_or_none()
    if analysis is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis result not found")

    return AnalysisResultRead.model_validate(analysis)
