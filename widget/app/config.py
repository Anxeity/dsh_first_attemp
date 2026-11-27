"""Конфигурация модуля консультации (виджет).

Все значения можно переопределить переменными окружения
(названия совпадают с именами полей, регистр не важен):
LLM_BASE_URL, LLM_MODEL, LLM_API_KEY, LLM_TIMEOUT, LLM_MAX_TOKENS,
LLM_TEMPERATURE, EMBEDDING_MODEL, RAG_TOP_K, KNOWLEDGE_DIR,
ENV, LOG_LEVEL, CORS_ORIGINS.

LLM_* — строка подключения к локальному OpenAI-совместимому серверу
(vLLM / LM Studio / llama.cpp / Ollama). Значения подаются через docker
compose из живого .env в корне репозитория — секреты не попадают в git
(.gitignore игнорирует .env / .env.*).
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Настройки модуля консультации (pydantic-settings)."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    env: str = "development"
    log_level: str = "INFO"
    cors_origins: str = "*"

    # --- Подключение к LLM (OpenAI-совместимый протокол) ---------------
    # Строка подключения: корень API вашего сервера (с /v1 у vLLM и др.).
    llm_base_url: str = "http://host.docker.internal:11434/v1"
    llm_model: str = "llama3.1"
    llm_api_key: str = ""
    llm_timeout: float = 60.0
    llm_max_tokens: int = 512
    llm_temperature: float = 0.2

    # --- RAG -------------------------------------------------------------
    # Имя модели эмбеддингов на том же сервере. Пусто (по умолчанию) —
    # используется локальный fallback-эмбеддер (n-gram hash), сеть не нужна.
    embedding_model: str = ""
    rag_top_k: int = 3
    knowledge_dir: str = "knowledge"

    @property
    def cors_origin_list(self) -> list[str]:
        """CORS_ORIGINS как список (через запятую)."""
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
