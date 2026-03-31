from typing import Any


def clamp(value: float, minimum: float, maximum: float) -> float:
    return max(minimum, min(maximum, value))


def closeness_score(value: float, ideal_min: float, ideal_max: float, tolerance: float) -> float:
    if ideal_min <= value <= ideal_max:
        return 10.0
    distance = ideal_min - value if value < ideal_min else value - ideal_max
    return clamp(10.0 - (distance / max(tolerance, 1e-6)) * 10.0, 0.0, 10.0)


class ScoringEngine:
    def score(self, audio: dict[str, Any], pose: dict[str, Any], face: dict[str, Any]) -> dict[str, Any]:
        speaking_pace = closeness_score(audio["speaking_rate_wpm"], 110.0, 165.0, 65.0)
        tone_variation = clamp(audio["tone_variation"] * 10.0, 0.0, 10.0)
        speech_clarity = clamp(audio["clarity"] * 10.0, 0.0, 10.0)
        pause_score = closeness_score(audio["pause_frequency"], 4.0, 14.0, 12.0)
        energy_score = closeness_score(audio["energy"], 0.08, 0.22, 0.18)

        body_posture = clamp((pose["posture_stability"] * 0.55 + pose["body_alignment"] * 0.45) * 10.0, 0.0, 10.0)
        hand_gestures = (
            closeness_score(pose["gesture_frequency"], 8.0, 24.0, 18.0) * 0.6
            + clamp(pose["movement_confidence"] * 10.0, 0.0, 10.0) * 0.4
        )
        head_movement_score = closeness_score(pose["head_movement"], 0.02, 0.12, 0.12)
        body_language = clamp(body_posture * 0.45 + hand_gestures * 0.35 + head_movement_score * 0.20, 0.0, 10.0)

        facial_expressions = clamp(
            (
                face["emotional_engagement"] * 0.35
                + face["facial_expression_diversity"] * 0.25
                + face["smile_frequency"] * 0.15
                + face["eye_contact"] * 0.25
            )
            * 10.0,
            0.0,
            10.0,
        )
        eye_contact = clamp(face["eye_contact"] * 10.0, 0.0, 10.0)
        confidence = clamp(
            (
                pose["movement_confidence"] * 0.25
                + face["eye_contact"] * 0.25
                + audio["emotional_tone_score"] * 0.15
                + audio["clarity"] * 0.2
                + audio["tone_variation"] * 0.15
            )
            * 10.0,
            0.0,
            10.0,
        )
        voice_delivery = clamp(
            speaking_pace * 0.25
            + tone_variation * 0.2
            + speech_clarity * 0.25
            + pause_score * 0.15
            + energy_score * 0.15,
            0.0,
            10.0,
        )

        final_score = round(
            voice_delivery * 0.25
            + body_language * 0.25
            + facial_expressions * 0.20
            + speech_clarity * 0.15
            + confidence * 0.15,
            2,
        )

        return {
            "score": final_score,
            "voice_delivery": round(voice_delivery, 2),
            "body_language": round(body_language, 2),
            "facial_expressions": round(facial_expressions, 2),
            "speech_clarity": round(speech_clarity, 2),
            "confidence": round(confidence, 2),
            "tone_variation": round(tone_variation, 2),
            "speaking_pace": round(speaking_pace, 2),
            "body_posture": round(body_posture, 2),
            "hand_gestures": round(hand_gestures, 2),
            "eye_contact": round(eye_contact, 2),
            "overall_presentation_quality": round(
                (voice_delivery + body_language + facial_expressions + speech_clarity + confidence) / 5.0,
                2,
            ),
            "diagnostics": {
                "pause_score": round(pause_score, 2),
                "energy_score": round(energy_score, 2),
                "head_movement_score": round(head_movement_score, 2),
            },
        }
