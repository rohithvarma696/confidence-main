import json
import logging
import subprocess
from dataclasses import dataclass
from pathlib import Path

from app.core.config import get_settings

logger = logging.getLogger(__name__)


@dataclass
class VideoPreprocessResult:
    source_path: Path
    compressed_video_path: Path
    audio_path: Path
    frames_dir: Path
    frame_paths: list[Path]
    duration_seconds: float
    frame_rate: float
    width: int | None
    height: int | None
    metadata: dict


class FFmpegVideoProcessor:
    def __init__(self) -> None:
        self.settings = get_settings()

    def _run(self, command: list[str]) -> None:
        logger.info("Running command: %s", " ".join(command))
        subprocess.run(command, check=True, capture_output=True, text=True)

    def probe(self, video_path: Path) -> dict:
        command = [
            self.settings.ffprobe_binary,
            "-v",
            "error",
            "-print_format",
            "json",
            "-show_streams",
            "-show_format",
            str(video_path),
        ]
        completed = subprocess.run(command, check=True, capture_output=True, text=True)
        return json.loads(completed.stdout or "{}")

    def preprocess(self, video_path: Path, work_dir: Path) -> VideoPreprocessResult:
        work_dir.mkdir(parents=True, exist_ok=True)
        compressed_path = work_dir / "compressed.mp4"
        audio_path = work_dir / "audio.wav"
        frames_dir = work_dir / "frames"
        frames_dir.mkdir(parents=True, exist_ok=True)

        self._run(
            [
                self.settings.ffmpeg_binary,
                "-y",
                "-i",
                str(video_path),
                "-vf",
                "scale=-2:720,fps=10",
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-crf",
                "28",
                "-c:a",
                "aac",
                "-b:a",
                "128k",
                str(compressed_path),
            ]
        )
        self._run(
            [
                self.settings.ffmpeg_binary,
                "-y",
                "-i",
                str(compressed_path),
                "-vn",
                "-ac",
                "1",
                "-ar",
                "16000",
                str(audio_path),
            ]
        )
        self._run(
            [
                self.settings.ffmpeg_binary,
                "-y",
                "-i",
                str(compressed_path),
                "-vf",
                "fps=10",
                str(frames_dir / "frame_%05d.jpg"),
            ]
        )

        metadata = self.probe(compressed_path)
        video_stream = next((stream for stream in metadata.get("streams", []) if stream.get("codec_type") == "video"), {})
        duration_seconds = float(video_stream.get("duration") or metadata.get("format", {}).get("duration") or 0.0)
        raw_rate = video_stream.get("avg_frame_rate", "10/1")
        num, den = raw_rate.split("/", 1) if "/" in raw_rate else (raw_rate, "1")
        frame_rate = float(num) / max(float(den), 1.0)

        return VideoPreprocessResult(
            source_path=video_path,
            compressed_video_path=compressed_path,
            audio_path=audio_path,
            frames_dir=frames_dir,
            frame_paths=sorted(frames_dir.glob("*.jpg")),
            duration_seconds=duration_seconds,
            frame_rate=frame_rate,
            width=video_stream.get("width"),
            height=video_stream.get("height"),
            metadata=metadata,
        )
