from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


SERVER_DIR = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    database_url: str = "sqlite:///./data/stonetag.db"
    secret_key: str = "dev-secret-change-me"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    llama_cloud_api_key: str = ""
    app_latest_version: str = "1.0.0"
    app_minimum_version: str = "1.0.0"
    app_download_url: str = "https://github.com/luigiverderio/stonetag/releases/latest"

    model_config = SettingsConfigDict(
        env_file=(SERVER_DIR / ".env",),
        env_file_encoding="utf-8-sig",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
