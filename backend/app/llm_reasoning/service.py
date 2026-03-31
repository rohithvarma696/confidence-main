import json
import logging
from functools import cached_property
from typing import Any

import torch

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class LLMReasoningService:
    def __init__(self) -> None:
        self.settings = get_settings()

    @cached_property
    def generator(self):
        if not self.settings.enable_llm_reasoning:
            return None

        try:
            from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig, pipeline
        except Exception as exc:  # pragma: no cover
            logger.warning("Transformers unavailable, using rule-based reasoning: %s", exc)
            return None

        try:
            quantization_config = None
            if torch.cuda.is_available():
                try:
                    quantization_config = BitsAndBytesConfig(load_in_4bit=True)
                except Exception:
                    quantization_config = None

            tokenizer = AutoTokenizer.from_pretrained(self.settings.llm_model_name)
            model = AutoModelForCausalLM.from_pretrained(
                self.settings.llm_model_name,
                device_map="auto",
                quantization_config=quantization_config,
            )
            return pipeline("text-generation", model=model, tokenizer=tokenizer)
        except Exception as exc:  # pragma: no cover
            logger.warning("LLM model unavailable, using rule-based reasoning: %s", exc)
            return None

    def generate(self, metrics: dict[str, Any], scores: dict[str, Any]) -> dict[str, Any]:
        if self.generator is not None:
            try:
                prompt = self._build_prompt(metrics, scores)
                response = self.generator(
                    prompt,
                    max_new_tokens=320,
                    do_sample=False,
                    temperature=0.2,
                    return_full_text=False,
                )[0]["generated_text"]
                parsed = self._extract_json(response)
                if parsed:
                    return parsed
            except Exception as exc:  # pragma: no cover
                logger.warning("LLM generation failed, using rule-based reasoning: %s", exc)

        return self._rule_based_report(metrics, scores)

    def _build_prompt(self, metrics: dict[str, Any], scores: dict[str, Any]) -> str:
        return (
            "You are an AI speech coach. Return strict JSON with keys: "
            "score, voice_delivery, body_language, facial_expressions, confidence, strengths, weaknesses, improvements, summary. "
            f"Metrics: {json.dumps(metrics, default=str)} Scores: {json.dumps(scores, default=str)}"
        )

    def _extract_json(self, text: str) -> dict[str, Any] | None:
        start = text.find("{")
        end = text.rfind("}")
        if start == -1 or end == -1 or end <= start:
            return None
        try:
            return json.loads(text[start : end + 1])
        except json.JSONDecodeError:
            return None

    def _rule_based_report(self, metrics: dict[str, Any], scores: dict[str, Any]) -> dict[str, Any]:
        strengths: list[str] = []
        weaknesses: list[str] = []
        improvements: list[str] = []

        if scores["speech_clarity"] >= 7.5:
            strengths.append("Clear articulation and intelligible speech delivery")
        else:
            weaknesses.append("Speech clarity drops in parts of the presentation")
            improvements.append("Slow down slightly and over-enunciate key phrases")

        if scores["body_posture"] >= 7.5:
            strengths.append("Stable upright posture supports authority")
        else:
            weaknesses.append("Posture and alignment look inconsistent on camera")
            improvements.append("Keep shoulders level and reduce side-to-side sway")

        if scores["eye_contact"] >= 7.5:
            strengths.append("Eye contact feels steady and audience-facing")
        else:
            weaknesses.append("Eye contact could be stronger and more consistent")
            improvements.append("Place the camera closer to eye level and return to the lens more often")

        if scores["tone_variation"] >= 7.0:
            strengths.append("Vocal tone varies enough to keep the delivery lively")
        else:
            weaknesses.append("Tone variation is limited, which can sound flat")
            improvements.append("Add more pitch contrast on transitions and closing statements")

        if scores["hand_gestures"] < 6.5:
            improvements.append("Use a few deliberate open-hand gestures to reinforce major points")
        else:
            strengths.append("Gestures generally support the message without looking distracting")

        if metrics["face"]["stress_signals"] > 0.4:
            weaknesses.append("Facial stress signals are visible in several moments")
            improvements.append("Pause between sections and consciously relax your face before key points")

        return {
            "score": scores["score"],
            "voice_delivery": scores["voice_delivery"],
            "body_language": scores["body_language"],
            "facial_expressions": scores["facial_expressions"],
            "confidence": scores["confidence"],
            "strengths": strengths[:4],
            "weaknesses": weaknesses[:4],
            "improvements": improvements[:4],
            "summary": (
                f"The presentation earns {scores['score']}/10 overall, with voice delivery at "
                f"{scores['voice_delivery']} and confidence at {scores['confidence']}."
            ),
        }
