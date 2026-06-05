# Copyright 2026 Daniel Maturana — see LICENSE for terms.
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings, loaded from the environment / a local .env file."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+asyncpg://mediatrack:mediatrack@localhost:5434/mediatrack"

    # Object store (SeaweedFS via the S3 API) for document blobs — see docker-compose.
    s3_endpoint_url: str = "http://localhost:8333"
    s3_access_key: str = "meditrack"
    s3_secret_key: str = "meditracksecret"
    s3_bucket: str = "meditrack-documents"

    # Self-hosted embedding service (Qwen3-Embedding-0.6B) — see docker-compose.
    embedding_url: str = "http://localhost:8081"
    embedding_model: str = "Qwen/Qwen3-Embedding-0.6B"

    app_name: str = "MediTrack API"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"
    cors_origins: list[str] = []


settings = Settings()
