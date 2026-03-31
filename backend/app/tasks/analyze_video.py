import asyncio
import logging
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.db.session import AsyncSessionLocal
from app.models.analysis_result import AnalysisResult
from app.models.enums import AnalysisStatus, VideoStatus
from app.services.analysis_pipeline import AnalysisPipeline
from app.services.storage import get_storage_service
from app.tasks.celery_app import celery_app
from app.utils.files import ensure_temp_dir, remove_path

logger = logging.getLogger(__name__)


async def _run_analysis_task(analysis_id: str, task_id: str) -> dict[str, str]:
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(AnalysisResult).options(selectinload(AnalysisResult.video)).where(AnalysisResult.id == UUID(analysis_id))
        )
        analysis = result.scalar_one()
        video = analysis.video
        work_dir = ensure_temp_dir("jobs", analysis_id)
        source_path = work_dir / Path(video.storage_key).name
        storage = get_storage_service()
        pipeline = AnalysisPipeline()

        try:
            analysis.task_id = task_id
            analysis.started_at = datetime.now(timezone.utc)
            analysis.status = AnalysisStatus.processing
            analysis.progress = 0.05
            video.status = VideoStatus.processing
            await db.commit()

            await asyncio.to_thread(storage.download_file, video.storage_key, source_path)
            preprocess_result = await asyncio.to_thread(pipeline.preprocess, source_path, work_dir / "artifacts")

            video.duration_seconds = preprocess_result.duration_seconds
            video.metadata_json = {
                "width": preprocess_result.width,
                "height": preprocess_result.height,
                "frame_rate": preprocess_result.frame_rate,
                "frame_count": len(preprocess_result.frame_paths),
            }
            analysis.progress = 0.25
            await db.commit()

            audio_metrics = await asyncio.to_thread(pipeline.analyze_audio, preprocess_result)
            analysis.progress = 0.5
            await db.commit()

            pose_metrics = await asyncio.to_thread(pipeline.analyze_pose, preprocess_result)
            analysis.progress = 0.7
            await db.commit()

            face_metrics = await asyncio.to_thread(pipeline.analyze_face, preprocess_result)
            analysis.progress = 0.85
            await db.commit()

            metrics = {
                "video": {
                    "duration_seconds": preprocess_result.duration_seconds,
                    "frame_rate": preprocess_result.frame_rate,
                    "frame_count": len(preprocess_result.frame_paths),
                    "width": preprocess_result.width,
                    "height": preprocess_result.height,
                },
                "audio": audio_metrics,
                "pose": pose_metrics,
                "face": face_metrics,
            }
            scores = await asyncio.to_thread(pipeline.score, audio_metrics, pose_metrics, face_metrics)
            report = await asyncio.to_thread(pipeline.synthesize_report, metrics, scores)

            analysis.metrics_json = metrics
            analysis.report_json = report
            analysis.final_score = scores["score"]
            analysis.completed_at = datetime.now(timezone.utc)
            analysis.status = AnalysisStatus.completed
            analysis.progress = 1.0
            analysis.error_message = None
            video.status = VideoStatus.completed
            await db.commit()
            return {"analysis_id": analysis_id, "status": "completed"}
        except Exception as exc:  # pragma: no cover
            logger.exception("Analysis task failed for %s", analysis_id)
            analysis.completed_at = datetime.now(timezone.utc)
            analysis.status = AnalysisStatus.failed
            analysis.progress = 1.0
            analysis.error_message = str(exc)
            video.status = VideoStatus.failed
            await db.commit()
            raise
        finally:
            remove_path(work_dir)


@celery_app.task(name="app.tasks.analyze_video.analyze_video_task", bind=True)
def analyze_video_task(self, analysis_id: str) -> dict[str, str]:
    return asyncio.run(_run_analysis_task(analysis_id, self.request.id))
