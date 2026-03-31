from pathlib import Path
from typing import Any

from app.audio_analysis import AudioAnalysisService
from app.face_analysis import FaceAnalysisService
from app.llm_reasoning import LLMReasoningService
from app.pose_analysis import PoseAnalysisService
from app.scoring_engine import ScoringEngine
from app.video_processing import FFmpegVideoProcessor, VideoPreprocessResult


class AnalysisPipeline:
    def __init__(self) -> None:
        self.video_processor = FFmpegVideoProcessor()
        self.audio_service = AudioAnalysisService()
        self.pose_service = PoseAnalysisService()
        self.face_service = FaceAnalysisService()
        self.scoring_engine = ScoringEngine()
        self.reasoner = LLMReasoningService()

    def preprocess(self, video_path: Path, work_dir: Path) -> VideoPreprocessResult:
        return self.video_processor.preprocess(video_path, work_dir)

    def analyze_audio(self, preprocess_result: VideoPreprocessResult) -> dict[str, Any]:
        return self.audio_service.analyze(preprocess_result.audio_path, preprocess_result.duration_seconds)

    def analyze_pose(self, preprocess_result: VideoPreprocessResult) -> dict[str, Any]:
        return self.pose_service.analyze(preprocess_result.frame_paths, preprocess_result.frame_rate)

    def analyze_face(self, preprocess_result: VideoPreprocessResult) -> dict[str, Any]:
        return self.face_service.analyze(preprocess_result.frame_paths, preprocess_result.frame_rate)

    def score(self, audio: dict[str, Any], pose: dict[str, Any], face: dict[str, Any]) -> dict[str, Any]:
        return self.scoring_engine.score(audio, pose, face)

    def synthesize_report(self, metrics: dict[str, Any], scores: dict[str, Any]) -> dict[str, Any]:
        report = self.reasoner.generate(metrics, scores)
        report["overall_presentation_quality"] = scores["overall_presentation_quality"]
        report["speech_clarity"] = scores["speech_clarity"]
        report["tone_variation"] = scores["tone_variation"]
        report["speaking_pace"] = scores["speaking_pace"]
        report["body_posture"] = scores["body_posture"]
        report["hand_gestures"] = scores["hand_gestures"]
        report["eye_contact"] = scores["eye_contact"]
        report["timelines"] = {
            "speech_pace": metrics["audio"]["speech_pace_timeline"],
            "gesture_frequency": metrics["pose"]["gesture_frequency_timeline"],
            "emotion": metrics["face"]["emotion_timeline"] or metrics["audio"]["emotion_timeline"],
        }
        report["raw_scores"] = scores
        return report
