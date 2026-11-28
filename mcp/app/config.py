"""Конфигурация модуля mcp/ (переменные окружения, pydantic-settings).

Модуль — адаптер MCP ⇄ REST: единственная внешняя зависимость —
основной бэкенд api/ (API_BASE_URL). Секретов нет.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    env: str = "development"
    log_level: str = "INFO"
    # Основной бэкенд (внутри compose — http://api:8000; локально — 8000).
    api_base_url: str = "http://localhost:8000"
    api_timeout: float = 15.0


@lru_cache
def get_settings() -> Settings:
    return Settings()
