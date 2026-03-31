from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Confidence AI Speech Coach"
    environment: str = "development"
    debug: bool = False
    api_prefix: str = "/api"
    frontend_origin: str = "http://localhost:5173"

    database_url: str = "postgresql+asyncpg://confidence:confidence@localhost:5432/confidence"
    celery_broker_url: str = "redis://localhost:6379/0"
    celery_result_backend: str = "redis://localhost:6379/1"

    jwt_secret_key: str = "change-me"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24

    s3_endpoint_url: str = "http://localhost:9000"
    s3_access_key: str = "minioadmin"
    s3_secret_key: str = "minioadmin"
    s3_bucket: str = "speech-videos"
    s3_region: str = "us-east-1"
    s3_secure: bool = False

    max_upload_mb: int = 512
    allowed_video_extensions: list[str] = Field(default_factory=lambda: [".mp4", ".mov", ".m4v", ".avi", ".mkv"])
    temp_dir: str = "/tmp/confidence"
    ffmpeg_binary: str = "ffmpeg"
    ffprobe_binary: str = "ffprobe"

    whisper_model_size: str = "base"
    whisper_device: str = "cpu"
    whisper_compute_type: str = "int8"

    llm_model_name: str = "Qwen/Qwen2.5-3B-Instruct"
    enable_llm_reasoning: bool = True

    frame_batch_size: int = 16
    frame_sampling_stride: int = 2

    upload_rate_limit: str = "10/minute"
    analysis_rate_limit: str = "20/minute"


@lru_cache
def get_settings() -> Settings:
    return Settings()
