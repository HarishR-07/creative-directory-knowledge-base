from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    app_name: str = "Creative Directory Knowledge Base"
    app_env: str = "development"
    database_url: str = "sqlite:///./creative_directory.db"
    app_secret_key: str | None = None
    admin_username: str | None = Field(default=None, min_length=1, max_length=120)
    admin_password_hash: str | None = Field(default=None, min_length=1, max_length=512)
    access_token_minutes: int = Field(default=30, ge=5, le=60)
    embedding_provider: str | None = None
    model_config = SettingsConfigDict(env_file=PROJECT_ENV_FILE, extra="ignore")


settings = Settings()
