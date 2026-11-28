"""MCP-клиент модуля mcp/: инструменты create_order / list_honeys.

Транспорт — streamable HTTP (MCP-протокол). Сеанс MCP создаётся на
каждый вызов инструмента: просто и предсказуемо при малом QPS.
httpx-клиент подставляется в тестах (ASGITransport к фейковому
FastMCP-серверу — сеть не нужна).
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, Any

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client
from mcp.shared.exceptions import McpError
from mcp.types import TextContent

from app.config import Settings

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

logger = logging.getLogger(__name__)


class McpUnavailableError(Exception):
    """MCP-сервер недоступен (сеть/соединение/протокол)."""


class McpToolError(Exception):
    """MCP-сервер вернул isError (например, api/ отклонил данные)."""

    def __init__(self, tool: str, message: str) -> None:
        self.tool = tool
        self.message = message
        super().__init__(f"инструмент {tool}: {message}")


class McpOrderClient:
    """Тонкая обёртка над MCP-сеансом: call_tool(name, arguments) → текст."""

    def __init__(self, settings: Settings, client: httpx.AsyncClient | None = None) -> None:
        self._url = settings.mcp_url
        self._timeout = settings.mcp_timeout
        self._client = client  # тесты: клиент с ASGITransport/MockTransport

    def _client_factory(self, **kwargs: Any) -> AsyncIterator[httpx.AsyncClient]:
        """Фабрика для streamablehttp_client: свой или общий (тестовый) клиент."""

        @asynccontextmanager
        async def factory(**factory_kwargs: Any) -> AsyncIterator[httpx.AsyncClient]:
            if self._client is not None:
                yield self._client
                return
            client = httpx.AsyncClient(**factory_kwargs)
            try:
                yield client
            finally:
                await client.aclose()

        return factory

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> str:
        """Вызвать инструмент и вернуть текстовый результат.

        McpUnavailableError — сервер не ответил; McpToolError — isError.
        """
        try:
            async with streamablehttp_client(
                self._url,
                timeout=self._timeout,
                httpx_client_factory=self._client_factory(),
            ) as (read_stream, write_stream, _get_session_id):
                async with ClientSession(read_stream, write_stream) as session:
                    await session.initialize()
                    result = await session.call_tool(name, arguments)
        except McpUnavailableError:
            raise
        except McpError as error:
            # Ошибка протокола (например, неизвестный инструмент).
            logger.warning("mcp: протокольная ошибка: %s", error)
            raise McpToolError(name, f"ошибка MCP-протокола: {error}") from error
        except Exception as error:
            logger.warning("mcp: сервер недоступен: %s", error)
            raise McpUnavailableError(
                f"MCP-сервер недоступен ({error.__class__.__name__})"
            ) from error
        if result.isError:
            raise McpToolError(name, _extract_text(result.content))
        return _extract_text(result.content)

    async def aclose(self) -> None:
        """Закрыть подставленный (тестовый) клиент; свой не создаётся заранее."""
        if self._client is not None:
            await self._client.aclose()


def _extract_text(content: list[Any]) -> str:
    """Текст из блоков содержимого tool-результата (TextContent)."""
    parts = [block.text for block in content if isinstance(block, TextContent)]
    return "\n".join(parts).strip()
