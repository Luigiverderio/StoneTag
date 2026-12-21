from functools import lru_cache
from pathlib import Path

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


SERVER_DIR = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    database_url: str
    allow_sqlite_database: bool = False
    secret_key: str = "dev-secret-change-me"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 43200  # 30 dias (login persistente no app desktop)
    llama_cloud_api_key: str = ""
    app_latest_version: str = "1.1.0"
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
        "http://localhost:5174,"
        "http://127.0.0.1:5174,"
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

    @field_validator("database_url")
    @classmethod
    def normalize_database_url(cls, value: str) -> str:
        database_url = value.strip()
        if not database_url:
            raise ValueError("DATABASE_URL e obrigatoria e deve apontar para o Neon/Postgres.")
        if database_url.startswith("postgres://"):
            database_url = database_url.replace("postgres://", "postgresql://", 1)
        return database_url

    @model_validator(mode="after")
    def validate_database_url(self) -> "Settings":
        if self.database_url.startswith("sqlite"):
            if self.allow_sqlite_database:
                return self
            raise ValueError("SQLite/local database nao e permitido. Use uma DATABASE_URL do Neon/Postgres.")
        if not self.database_url.startswith(("postgresql://", "postgresql+psycopg2://")):
            raise ValueError("DATABASE_URL deve usar PostgreSQL remoto, por exemplo postgresql://...")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
