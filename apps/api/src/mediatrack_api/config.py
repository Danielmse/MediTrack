from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings, loaded from the environment / a local .env file."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+asyncpg://mediatrack:mediatrack@localhost:5434/mediatrack"

    app_name: str = "MediTrack API"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"


settings = Settings()
