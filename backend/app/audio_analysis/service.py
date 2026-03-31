import logging
import math
import re
from functools import cached_property
from pathlib import Path
from typing import Any

import librosa
import numpy as np
import soundfile as sf

from app.core.config import get_settings

logger = logging.getLogger(__name__)


def clamp(value: float, minimum: float, maximum: float) -> float:
    return max(minimum, min(maximum, value))


class AudioAnalysisService:
    def __init__(self) -> None:
        self.settings = get_settings()

    @cached_property
    def whisper_model(self):
        from faster_whisper import WhisperModel

        return WhisperModel(
            self.settings.whisper_model_size,
            device=self.settings.whisper_device,
            compute_type=self.settings.whisper_compute_type,
        )

    @cached_property
    def speechbrain_classifier(self):
        try:
            from speechbrain.inference.interfaces import foreign_class
        except Exception as exc:  # pragma: no cover
            logger.warning("SpeechBrain import unavailable: %s", exc)
            return None

        try:
            return foreign_class(
                source="speechbrain/emotion-recognition-wav2vec2-IEMOCAP",
                pymodule_file="custom_interface.py",
                classname="CustomEncoderWav2vec2Classifier",
            )
        except Exception as exc:  # pragma: no cover
            logger.warning("SpeechBrain model unavailable: %s", exc)
            return None

    def _transcribe(self, audio_path: Path) -> tuple[str, list[dict[str, Any]]]:
        try:
            segments, _ = self.whisper_model.transcribe(str(audio_path), vad_filter=True, beam_size=5)
            serialised = [
                {"start": float(segment.start), "end": float(segment.end), "text": segment.text.strip()}
                for segment in segments
            ]
            transcript = " ".join(segment["text"] for segment in serialised).strip()
            return transcript, serialised
        except Exception as exc:  # pragma: no cover
            logger.warning("Whisper transcription fallback in use: %s", exc)
            return "", []

    def _extract_signal(self, audio_path: Path) -> tuple[np.ndarray, int]:
        signal, sample_rate = sf.read(audio_path)
        if signal.ndim > 1:
            signal = signal.mean(axis=1)
        return signal.astype(np.float32), sample_rate

    def _pyaudio_features(self, signal: np.ndarray, sample_rate: int) -> dict[str, float]:
        try:
            from pyAudioAnalysis import ShortTermFeatures
        except Exception as exc:  # pragma: no cover
            logger.warning("pyAudioAnalysis import unavailable: %s", exc)
            return {}

        try:
            features, names = ShortTermFeatures.feature_extraction(
                signal,
                sample_rate,
                int(0.050 * sample_rate),
                int(0.025 * sample_rate),
            )
        except Exception as exc:  # pragma: no cover
            logger.warning("pyAudioAnalysis extraction failed: %s", exc)
            return {}

        output: dict[str, float] = {}
        for name in ("energy", "zcr", "spectral_entropy", "spectral_centroid", "spectral_flux"):
            if name in names:
                output[name] = float(np.mean(features[names.index(name)]))
        return output

    def _compute_pauses(self, signal: np.ndarray, sample_rate: int, duration_seconds: float) -> tuple[float, list[dict[str, float]]]:
        hop = max(1, int(0.025 * sample_rate))
        frame = max(1, int(0.050 * sample_rate))
        rms = librosa.feature.rms(y=signal, frame_length=frame, hop_length=hop)[0]
        times = librosa.frames_to_time(np.arange(len(rms)), sr=sample_rate, hop_length=hop)
        threshold = max(float(np.median(rms) * 0.35), 1e-5)
        silent = rms < threshold

        pauses = []
        start = None
        for idx, is_silent in enumerate(silent):
            if is_silent and start is None:
                start = float(times[idx])
            if not is_silent and start is not None:
                end = float(times[idx])
                if end - start >= 0.2:
                    pauses.append({"start": start, "end": end, "duration": end - start})
                start = None

        if start is not None:
            end = float(times[-1]) if len(times) else duration_seconds
            if end - start >= 0.2:
                pauses.append({"start": start, "end": end, "duration": end - start})

        return len(pauses) / max(duration_seconds / 60.0, 1e-6), pauses

    def _compute_pitch(self, signal: np.ndarray, sample_rate: int) -> tuple[float, list[dict[str, float]]]:
        try:
            pitch = librosa.yin(signal, fmin=70, fmax=350, sr=sample_rate)
            pitch = pitch[np.isfinite(pitch)]
        except Exception:
            pitch = np.array([], dtype=np.float32)

        if pitch.size == 0:
            return 0.0, []

        timeline = [
            {"time": float(t), "value": float(v)}
            for t, v in zip(np.linspace(0.0, len(signal) / sample_rate, num=pitch.size, endpoint=False), pitch)
        ]
        variation = float(np.std(pitch) / max(np.mean(pitch), 1e-6))
        return variation, timeline

    def _compute_energy(self, signal: np.ndarray, sample_rate: int) -> tuple[float, list[dict[str, float]]]:
        rms = librosa.feature.rms(y=signal)[0]
        times = librosa.times_like(rms, sr=sample_rate)
        return float(np.mean(rms)), [{"time": float(t), "value": float(v)} for t, v in zip(times, rms)]

    def _emotion_label_from_chunk(self, energy_value: float, pitch_value: float) -> tuple[str, float]:
        if energy_value > 0.18 and pitch_value > 190:
            return "engaged", 0.86
        if energy_value > 0.12 and pitch_value > 150:
            return "confident", 0.78
        if energy_value < 0.05:
            return "flat", 0.42
        return "steady", 0.65

    def _detect_emotion(
        self,
        audio_path: Path,
        duration_seconds: float,
        energy_timeline: list[dict[str, float]],
        pitch_timeline: list[dict[str, float]],
    ) -> tuple[str, float, list[dict[str, Any]]]:
        label = "steady"
        score = 0.65
        if self.speechbrain_classifier is not None:
            try:
                _, _, _, predicted = self.speechbrain_classifier.classify_file(str(audio_path))
                label = str(predicted[0]) if isinstance(predicted, (list, tuple)) else str(predicted)
                score = 0.8 if label.lower() in {"happy", "excited", "surprised"} else 0.68
            except Exception as exc:  # pragma: no cover
                logger.warning("SpeechBrain classification failed, using heuristics: %s", exc)

        timeline = []
        window_seconds = 5.0
        for index in range(max(1, int(math.ceil(duration_seconds / window_seconds)))):
            start = index * window_seconds
            end = min(duration_seconds, start + window_seconds)
            energy_chunk = [item["value"] for item in energy_timeline if start <= item["time"] < end]
            pitch_chunk = [item["value"] for item in pitch_timeline if start <= item["time"] < end]
            chunk_label, chunk_score = self._emotion_label_from_chunk(
                float(np.mean(energy_chunk)) if energy_chunk else 0.0,
                float(np.mean(pitch_chunk)) if pitch_chunk else 140.0,
            )
            timeline.append({"time": round(start, 2), "label": chunk_label, "score": round(chunk_score, 2)})

        return label.lower(), score, timeline

    def _compute_clarity(self, signal: np.ndarray, sample_rate: int, pyaudio_features: dict[str, float]) -> float:
        flatness = librosa.feature.spectral_flatness(y=signal)[0]
        non_silent_intervals = librosa.effects.split(signal, top_db=25)
        voiced_ratio = clamp(float(non_silent_intervals.shape[0]) / 12.0, 0.0, 1.0)
        zcr = pyaudio_features.get("zcr", float(np.mean(librosa.feature.zero_crossing_rate(signal))))
        centroid = pyaudio_features.get(
            "spectral_centroid",
            float(np.mean(librosa.feature.spectral_centroid(y=signal, sr=sample_rate))),
        )
        clarity = (1.0 - float(np.mean(flatness))) * 0.5
        clarity += voiced_ratio * 0.2
        clarity += clamp(1.0 - zcr, 0.0, 1.0) * 0.1
        clarity += clamp(centroid / 4000.0, 0.0, 1.0) * 0.2
        return clamp(clarity, 0.0, 1.0)

    def analyze(self, audio_path: Path, duration_seconds: float) -> dict[str, Any]:
        signal, sample_rate = self._extract_signal(audio_path)
        transcript, segments = self._transcribe(audio_path)
        pyaudio_features = self._pyaudio_features(signal, sample_rate)
        pause_frequency, pauses = self._compute_pauses(signal, sample_rate, duration_seconds)
        pitch_variation, pitch_timeline = self._compute_pitch(signal, sample_rate)
        energy, energy_timeline = self._compute_energy(signal, sample_rate)
        emotional_tone, emotional_score, emotion_timeline = self._detect_emotion(
            audio_path,
            duration_seconds,
            energy_timeline,
            pitch_timeline,
        )
        clarity = self._compute_clarity(signal, sample_rate, pyaudio_features)

        word_count = len(re.findall(r"\b[\w'-]+\b", transcript))
        speaking_rate = word_count / max(duration_seconds / 60.0, 1e-6)
        speech_pace_timeline = []
        for segment in segments:
            segment_duration = max(segment["end"] - segment["start"], 0.1)
            segment_words = len(re.findall(r"\b[\w'-]+\b", segment["text"]))
            speech_pace_timeline.append(
                {"time": round(segment["start"], 2), "value": round(segment_words / (segment_duration / 60.0), 2)}
            )

        return {
            "transcript": transcript,
            "segments": segments,
            "word_count": word_count,
            "speaking_rate_wpm": round(speaking_rate, 2),
            "pause_frequency": round(pause_frequency, 2),
            "pause_count": len(pauses),
            "pauses": pauses,
            "pitch_variation": round(pitch_variation, 4),
            "energy": round(energy, 4),
            "emotional_tone": emotional_tone,
            "emotional_tone_score": round(emotional_score, 2),
            "clarity": round(clarity, 3),
            "tone_variation": round(clamp(pitch_variation * 8.0, 0.0, 1.0), 3),
            "speech_pace_timeline": speech_pace_timeline,
            "emotion_timeline": emotion_timeline,
            "energy_timeline": energy_timeline[:: max(1, len(energy_timeline) // 60 or 1)],
            "pitch_timeline": pitch_timeline[:: max(1, len(pitch_timeline) // 60 or 1)],
            "pyaudio_features": pyaudio_features,
        }
