import logging
import math
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from app.core.config import get_settings

logger = logging.getLogger(__name__)


def clamp(value: float, minimum: float, maximum: float) -> float:
    return max(minimum, min(maximum, value))


class PoseAnalysisService:
    def __init__(self) -> None:
        self.settings = get_settings()

    def _load_pose(self):
        import mediapipe as mp

        return mp.solutions.pose.Pose(static_image_mode=True, model_complexity=1, min_detection_confidence=0.5)

    def analyze(self, frame_paths: list[Path], frame_rate: float) -> dict[str, Any]:
        sampled_frames = frame_paths[:: max(1, self.settings.frame_sampling_stride)]
        if not sampled_frames:
            return self._neutral_result()

        try:
            pose = self._load_pose()
        except Exception as exc:  # pragma: no cover
            logger.warning("MediaPipe unavailable, using neutral pose metrics: %s", exc)
            return self._neutral_result()

        posture_scores: list[float] = []
        alignment_scores: list[float] = []
        head_positions: list[tuple[float, float]] = []
        wrist_distances: list[float] = []
        visibility_scores: list[float] = []
        gesture_timeline: list[dict[str, float]] = []

        for index, path in enumerate(sampled_frames):
            image = cv2.imread(str(path))
            if image is None:
                continue

            result = pose.process(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
            if not result.pose_landmarks:
                continue

            landmarks = result.pose_landmarks.landmark
            nose = landmarks[0]
            left_shoulder = landmarks[11]
            right_shoulder = landmarks[12]
            left_elbow = landmarks[13]
            right_elbow = landmarks[14]
            left_wrist = landmarks[15]
            right_wrist = landmarks[16]
            left_hip = landmarks[23]
            right_hip = landmarks[24]

            shoulder_slope = abs(left_shoulder.y - right_shoulder.y)
            hip_slope = abs(left_hip.y - right_hip.y)
            torso_center_x = (left_shoulder.x + right_shoulder.x + left_hip.x + right_hip.x) / 4.0
            alignment_scores.append(1.0 - clamp((shoulder_slope + hip_slope + abs(torso_center_x - 0.5)) * 1.8, 0.0, 1.0))
            posture_scores.append(1.0 - clamp((shoulder_slope + hip_slope) * 2.0, 0.0, 1.0))
            head_positions.append((nose.x, nose.y))
            visibility_scores.append(float(np.mean([left_wrist.visibility, right_wrist.visibility, nose.visibility])))

            left_arm_open = math.dist((left_wrist.x, left_wrist.y), (left_elbow.x, left_elbow.y))
            right_arm_open = math.dist((right_wrist.x, right_wrist.y), (right_elbow.x, right_elbow.y))
            gesture_value = left_arm_open + right_arm_open
            wrist_distances.append(gesture_value)
            gesture_timeline.append(
                {
                    "time": round(index * self.settings.frame_sampling_stride / max(frame_rate, 1e-6), 2),
                    "value": round(gesture_value, 4),
                }
            )

        if not posture_scores:
            return self._neutral_result()

        head_movements = [math.dist(prev, curr) for prev, curr in zip(head_positions, head_positions[1:])]
        wrist_changes = [abs(curr - prev) for prev, curr in zip(wrist_distances, wrist_distances[1:])]
        duration_minutes = max((len(sampled_frames) / max(frame_rate, 1e-6)) / 60.0, 1e-6)
        gesture_frequency = sum(1 for delta in wrist_changes if delta > 0.04) / duration_minutes

        return {
            "posture_stability": round(float(np.mean(posture_scores)), 3),
            "head_movement": round(float(np.mean(head_movements)) if head_movements else 0.0, 3),
            "hand_gesture_intensity": round(float(np.mean(wrist_distances)), 3),
            "gesture_frequency": round(float(gesture_frequency), 2),
            "body_alignment": round(float(np.mean(alignment_scores)), 3),
            "movement_confidence": round(float(np.mean(visibility_scores)), 3),
            "gesture_frequency_timeline": gesture_timeline[:: max(1, len(gesture_timeline) // 50 or 1)],
            "sampled_frame_count": len(sampled_frames),
        }

    def _neutral_result(self) -> dict[str, Any]:
        return {
            "posture_stability": 0.65,
            "head_movement": 0.08,
            "hand_gesture_intensity": 0.18,
            "gesture_frequency": 8.0,
            "body_alignment": 0.68,
            "movement_confidence": 0.7,
            "gesture_frequency_timeline": [],
            "sampled_frame_count": 0,
        }
