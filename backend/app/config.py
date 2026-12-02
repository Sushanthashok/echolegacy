"""
EchoLegacy – Application Configuration
Reads settings from environment variables / .env file.
"""
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_URL = f"sqlite:///{ (BACKEND_DIR / 'echolegacy.db').as_posix() }"
DEFAULT_AUDIO_PATH = (BACKEND_DIR / "storage" / "audio").as_posix()
DEFAULT_MEDIA_PATH = (BACKEND_DIR / "storage" / "media").as_posix()

INSECURE_DEFAULT_SECRETS = {
    "change-me-at-least-32-chars-long-please",
    "another-secret-key-for-jwt-tokens",
    "change-me-jwt-secret-key-please",
}


def normalize_database_url(url: str) -> str:
    """Normalize Heroku/Render-style postgres:// URLs for SQLAlchemy 2.x."""
    if url.startswith("postgres://"):
        return "postgresql://" + url[len("postgres://"):]
    return url


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Application
    app_env: str = "development"
    app_secret_key: str = "change-me-at-least-32-chars-long-please"
    allowed_origins: str = "http://localhost:5173,http://localhost:3000"

    # Database
    database_url: str = DEFAULT_DB_URL

    # Auth / JWT
    jwt_secret_key: str = "another-secret-key-for-jwt-tokens"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 7
    media_token_expire_seconds: int = 120

    # Storage (local disk by default; set STORAGE_BACKEND=s3 for Cloudflare R2 / S3 / MinIO)
    storage_backend: Literal["local", "s3"] = "local"
    audio_storage_path: str = DEFAULT_AUDIO_PATH
    media_storage_path: str = DEFAULT_MEDIA_PATH
    s3_bucket: str = ""
    s3_endpoint_url: str = ""
    s3_region: str = "auto"
    s3_access_key_id: str = ""
    s3_secret_access_key: str = ""
    s3_use_presigned_urls: bool = False
    encrypt_audio: bool = False
    encryption_key: str = ""

    # Whisper / STT
    whisper_model_size: str = "base"
    whisper_device: str = "cpu"
    whisper_compute_type: str = "int8"

    # LLM
    llm_provider: Literal["mock", "gemini"] = "mock"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.1-flash-lite"

    # Logging
    log_level: str = "INFO"

    def validate_production_secrets(self) -> None:
        """Fail fast if production starts with weak or default secret keys."""
        if self.app_env.lower() != "production":
            return
        if (
            self.app_secret_key in INSECURE_DEFAULT_SECRETS
            or len(self.app_secret_key.strip()) < 32
        ):
            raise RuntimeError(
                "APP_SECRET_KEY must be set to a unique random value (>=32 chars) in production."
            )
        if (
            self.jwt_secret_key in INSECURE_DEFAULT_SECRETS
            or len(self.jwt_secret_key.strip()) < 32
        ):
            raise RuntimeError(
                "JWT_SECRET_KEY must be set to a unique random value (>=32 chars) in production."
            )

    @property
    def normalized_database_url(self) -> str:
        return normalize_database_url(self.database_url)

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.allowed_origins.split(",") if o.strip()]


@lru_cache()
def get_settings() -> Settings:
    return Settings()
