import logging
import math
from collections import Counter
from pathlib import Path
from typing import Any

import cv2
import numpy as np

logger = logging.getLogger(__name__)


def clamp(value: float, minimum: float, maximum: float) -> float:
    return max(minimum, min(maximum, value))


class FaceAnalysisService:
    def _load_face_mesh(self):
        import mediapipe as mp

        return mp.solutions.face_mesh.FaceMesh(
            static_image_mode=True,
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=0.5,
        )

    def analyze(self, frame_paths: list[Path], frame_rate: float) -> dict[str, Any]:
        if not frame_paths:
            return self._neutral_result()

        sample_step = max(1, len(frame_paths) // 30)
        sampled_frames = frame_paths[::sample_step]

        try:
            from deepface import DeepFace
        except Exception as exc:  # pragma: no cover
            logger.warning("DeepFace unavailable, using neutral face metrics: %s", exc)
            return self._neutral_result()

        try:
            face_mesh = self._load_face_mesh()
        except Exception as exc:  # pragma: no cover
            logger.warning("MediaPipe Face Mesh unavailable: %s", exc)
            face_mesh = None

        dominant_emotions: list[str] = []
        happy_flags: list[float] = []
        engagement_scores: list[float] = []
        stress_scores: list[float] = []
        eye_contact_scores: list[float] = []
        emotion_timeline: list[dict[str, Any]] = []

        for index, path in enumerate(sampled_frames):
            image = cv2.imread(str(path))
            if image is None:
                continue

            try:
                result = DeepFace.analyze(
                    img_path=str(path),
                    actions=["emotion"],
                    enforce_detection=False,
                    detector_backend="opencv",
                )
                if isinstance(result, list):
                    result = result[0]
            except Exception as exc:  # pragma: no cover
                logger.warning("DeepFace frame analysis failed for %s: %s", path.name, exc)
                continue

            emotions = result.get("emotion", {})
            dominant = str(result.get("dominant_emotion", "neutral")).lower()
            dominant_emotions.append(dominant)

            happy_score = float(emotions.get("happy", 0.0)) / 100.0
            neutral_score = float(emotions.get("neutral", 0.0)) / 100.0
            stress_score = (
                float(emotions.get("fear", 0.0))
                + float(emotions.get("sad", 0.0))
                + float(emotions.get("angry", 0.0))
                + float(emotions.get("disgust", 0.0))
            ) / 300.0

            happy_flags.append(1.0 if happy_score > 0.35 or dominant == "happy" else 0.0)
            engagement_scores.append(clamp((1.0 - neutral_score) * 0.6 + happy_score * 0.4, 0.0, 1.0))
            stress_scores.append(clamp(stress_score, 0.0, 1.0))
            eye_contact = self._estimate_eye_contact(image, face_mesh)
            eye_contact_scores.append(eye_contact)

            emotion_timeline.append(
                {
                    "time": round(index * sample_step / max(frame_rate, 1e-6), 2),
                    "label": dominant,
                    "score": round(max(emotions.values(), default=0.0) / 100.0, 2),
                }
            )

        if not dominant_emotions:
            return self._neutral_result()

        counter = Counter(dominant_emotions)
        probabilities = np.array(list(counter.values()), dtype=np.float32)
        probabilities = probabilities / probabilities.sum()
        entropy = -float(np.sum(probabilities * np.log2(probabilities + 1e-8)))
        diversity = clamp(entropy / math.log2(max(len(counter), 2)), 0.0, 1.0)

        return {
            "smile_frequency": round(float(np.mean(happy_flags)), 3),
            "eye_contact": round(float(np.mean(eye_contact_scores)), 3),
            "emotional_engagement": round(float(np.mean(engagement_scores)), 3),
            "stress_signals": round(float(np.mean(stress_scores)), 3),
            "facial_expression_diversity": round(diversity, 3),
            "dominant_emotions": counter.most_common(5),
            "emotion_timeline": emotion_timeline,
            "sampled_frame_count": len(sampled_frames),
        }

    def _estimate_eye_contact(self, image: np.ndarray, face_mesh) -> float:
        if face_mesh is None:
            return 0.68

        result = face_mesh.process(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
        if not result.multi_face_landmarks:
            return 0.6

        landmarks = result.multi_face_landmarks[0].landmark
        left_eye = landmarks[33]
        right_eye = landmarks[263]
        nose_tip = landmarks[1]
        eye_mid_x = (left_eye.x + right_eye.x) / 2.0
        eye_width = max(abs(right_eye.x - left_eye.x), 1e-6)
        offset = abs(nose_tip.x - eye_mid_x) / eye_width
        return clamp(1.0 - offset * 1.4, 0.0, 1.0)

    def _neutral_result(self) -> dict[str, Any]:
        return {
            "smile_frequency": 0.35,
            "eye_contact": 0.7,
            "emotional_engagement": 0.66,
            "stress_signals": 0.22,
            "facial_expression_diversity": 0.52,
            "dominant_emotions": [("neutral", 1)],
            "emotion_timeline": [],
            "sampled_frame_count": 0,
        }
