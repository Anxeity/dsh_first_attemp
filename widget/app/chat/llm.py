"""Клиент локальной LLM (OpenAI-совместимый протокол) на httpx.

Поддерживает любые OpenAI-совместимые серверы: Ollama, vLLM, LM Studio,
llama.cpp. Используются два эндпоинта: POST /chat/completions (генерация)
и GET /models (ping для /health/ready). Без тяжёлых SDK: полный контроль
над запросами и простой мокинг в тестах (httpx.MockTransport).
"""

import logging

import httpx

from app.config import Settings

logger = logging.getLogger(__name__)


class LlmError(Exception):
    """Ошибка LLM-сервера (база)."""


class LlmUnavailable(LlmError):
    """LLM недостижим / 5xx → HTTP 503 у виджета."""


class LlmBadResponse(LlmError):
    """LLM отклонил запрос (4xx) или ответил некорректно → HTTP 502."""


class LlmClient:
    """Тонкая обёртка над OpenAI-совместимым /chat/completions."""

    def __init__(self, settings: Settings, client: httpx.AsyncClient | None = None):
        self._settings = settings
        self._client = client or httpx.AsyncClient(timeout=settings.llm_timeout)
        self._owns_client = client is None

    def _url(self, path: str) -> str:
        """Полный URL: строка подключения из конфига + путь эндпоинта."""
        return f"{self._settings.llm_base_url.rstrip('/')}{path}"

    def _headers(self) -> dict[str, str]:
        headers = {"content-type": "application/json"}
        if self._settings.llm_api_key:
            headers["authorization"] = f"Bearer {self._settings.llm_api_key}"
        return headers

    async def complete(self, messages: list[dict[str, str]]) -> str:
        """Генерирует ответ на сообщения (system → ... → user)."""
        payload = {
            "model": self._settings.llm_model,
            "messages": messages,
            "max_tokens": self._settings.llm_max_tokens,
            "temperature": self._settings.llm_temperature,
        }
        try:
            response = await self._client.post(
                self._url("/chat/completions"), json=payload, headers=self._headers()
            )
        except httpx.HTTPError as exc:
            raise LlmUnavailable(
                f"не удалось связаться с LLM-сервером: {exc.__class__.__name__}"
            ) from exc
        if response.status_code >= 500:
            raise LlmUnavailable(f"LLM-сервер вернул {response.status_code}")
        if response.status_code >= 400:
            raise LlmBadResponse(
                f"LLM-сервер отклонил запрос ({response.status_code}): {response.text[:200]}"
            )
        try:
            data = response.json()
            content = data["choices"][0]["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise LlmBadResponse("некорректный формат ответа LLM") from exc
        content = (content or "").strip()
        if not content:
            raise LlmBadResponse("LLM вернул пустой ответ")
        return content

    async def ping(self) -> bool:
        """GET /models: жив ли сервер (для /health/ready)."""
        try:
            response = await self._client.get(
                self._url("/models"), timeout=5.0, headers=self._headers()
            )
        except httpx.HTTPError:
            return False
        # 2xx/3xx — сервер отвечает. 4xx (например, нет /models) — сервер
        # жив, но эндпоинт не подтверждает готовность к чату: считаем down.
        return 200 <= response.status_code < 400

    async def aclose(self) -> None:
        if self._owns_client:
            await self._client.aclose()
