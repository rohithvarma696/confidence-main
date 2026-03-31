from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel

from app.models.enums import AnalysisStatus
from app.schemas.video import VideoRead


class AnalysisResultRead(BaseModel):
    id: UUID
    video_id: UUID
    status: AnalysisStatus
    progress: float
    final_score: float | None = None
    metrics_json: dict[str, Any] | None = None
    report_json: dict[str, Any] | None = None
    error_message: str | None = None
    task_id: str | None = None
    created_at: datetime
    completed_at: datetime | None = None
    video: VideoRead | None = None

    model_config = {"from_attributes": True}

