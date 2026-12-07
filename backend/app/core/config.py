from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Creative Directory Knowledge Base"
    app_env: str = "development"
    database_url: str = "sqlite:///./creative_directory.db"
    app_secret_key: str | None = None
    admin_username: str | None = None
    admin_password_hash: str | None = None
    access_token_minutes: int = 30
    embedding_provider: str | None = None
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
