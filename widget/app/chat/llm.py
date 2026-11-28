"""Клиент локальной LLM (OpenAI-совместимый протокол) на httpx.

Поддерживает любые OpenAI-совместимые серверы: Ollama, vLLM, LM Studio,
llama.cpp. Используются два эндпоинта: POST /chat/completions (генерация)
и GET /models (ping для /health/ready). Без тяжёлых SDK: полный контроль
над запросами и простой мокинг в тестах (httpx.MockTransport).

complete() возвращает Completion: текст и/или tool_calls (OpenAI
function-calling) — для создания заказов через MCP (см. app/orders/).
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from typing import Any

import httpx

from app.config import Settings

logger = logging.getLogger(__name__)


class LlmError(Exception):
    """Ошибка LLM-сервера (база)."""


class LlmUnavailable(LlmError):
    """LLM недостижим / 5xx → HTTP 503 у виджета."""


class LlmBadResponse(LlmError):
    """LLM отклонил запрос (4xx) или ответил некорректно → HTTP 502."""


@dataclass(slots=True)
class ToolCall:
    """Один вызов инструмента, запрошенный LLM (OpenAI tool_calls)."""

    id: str
    name: str
    arguments: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class Completion:
    """Ответ LLM: текст и/или список tool_calls."""

    content: str = ""
    tool_calls: list[ToolCall] = field(default_factory=list)


def _parse_tool_calls(raw: Any) -> list[ToolCall]:
    """tool_calls из ответа LLM (arguments — JSON-строка или объект)."""
    tool_calls: list[ToolCall] = []
    if not isinstance(raw, list):
        return tool_calls
    for index, item in enumerate(raw):
        if not isinstance(item, dict):
            continue
        function = item.get("function") or {}
        args_raw = function.get("arguments")
        if isinstance(args_raw, str):
            try:
                arguments = json.loads(args_raw)
            except ValueError:
                logger.warning("llm: tool_calls[%d]: аргументы не JSON", index)
                arguments = {}
        elif isinstance(args_raw, dict):
            arguments = args_raw
        else:
            arguments = {}
        if not isinstance(arguments, dict):
            arguments = {}
        tool_calls.append(
            ToolCall(
                id=str(item.get("id") or f"call_{index}"),
                name=str(function.get("name") or ""),
                arguments=arguments,
            )
        )
    return tool_calls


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

    async def complete(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> Completion:
        """Генерирует ответ (текст и/или tool_calls) на сообщения."""
        payload: dict[str, Any] = {
            "model": self._settings.llm_model,
            "messages": messages,
            "max_tokens": self._settings.llm_max_tokens,
            "temperature": self._settings.llm_temperature,
        }
        if tools:
            payload["tools"] = tools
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
            choices = data.get("choices") or []
            message = choices[0].get("message") or {} if choices else {}
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise LlmBadResponse("некорректный формат ответа LLM") from exc
        content = (message.get("content") or "").strip()
        tool_calls = _parse_tool_calls(message.get("tool_calls"))
        if not content and not tool_calls:
            raise LlmBadResponse("LLM вернул пустой ответ")
        return Completion(content=content, tool_calls=tool_calls)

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
