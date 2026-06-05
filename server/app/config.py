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
    enable_api_docs: bool = True
    bootstrap_admin_email: str = ""
    bootstrap_admin_password: str = ""
    bootstrap_admin_name: str = "Admin StoneTag"
    bootstrap_company_name: str = "Cliente StoneTag"
    bootstrap_plan_code: str = "pro"
    cors_origins: str = (
        "http://localhost:1420,"
        "http://127.0.0.1:1420,"
        "http://localhost:5173,"
        "http://127.0.0.1:5173,"
        "tauri://localhost"
    )
    cors_origin_regex: str = (
        r"^(tauri://localhost|"
        r"https?://(localhost|127\.0\.0\.1|tauri\.localhost)(:\d+)?)$"
    )

    model_config = SettingsConfigDict(
        env_file=(SERVER_DIR / ".env",),
        env_file_encoding="utf-8-sig",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
