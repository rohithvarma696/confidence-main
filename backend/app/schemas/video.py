from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from app.models.enums import AnalysisStatus, VideoStatus


class VideoRead(BaseModel):
    id: UUID
    original_filename: str
    mime_type: str
    status: VideoStatus
    size_bytes: int
    duration_seconds: float | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class VideoUploadResponse(BaseModel):
    video: VideoRead


class AnalyzeVideoRequest(BaseModel):
    video_id: UUID


class AnalyzeVideoResponse(BaseModel):
    analysis_id: UUID
    video_id: UUID
    task_id: str
    status: AnalysisStatus

