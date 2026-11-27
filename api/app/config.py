"""Конфигурация приложения.

Все значения можно переопределить переменными окружения
(названия совпадают с именами полей, регистр не важен):
ENV, DATABASE_URL, CORS_ORIGINS, LOG_LEVEL.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Настройки приложения (pydantic-settings)."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    env: str = "development"
    database_url: str = (
        "postgresql+psycopg://medovaya:medovaya@localhost:5432/medovaya"
    )
    cors_origins: str = "*"
    log_level: str = "INFO"

    @property
    def cors_origin_list(self) -> list[str]:
        """CORS_ORIGINS как список (через запятую)."""
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
