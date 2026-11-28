"""MCP-сервер (FastMCP, streamable HTTP @ /mcp).

Инструменты — адаптер MCP ⇄ REST основного бэкенда api/:
- list_honeys — каталог сортов с ценами;
- create_order — заявка на мёд.

Валидация и хранение данных — в api/ (правило 4 CONTEXT.md); здесь
только протокольный слой. Ошибки api/ (неверный телефон, недоступность)
возвращаются клиенту как tool-результат с isError — LLM-консультант
получит читаемый текст и сможет предложить пользователю альтернативу.
"""

from __future__ import annotations

import json
import logging

import httpx
from mcp.server.fastmcp import FastMCP

from app.api_client import ApiError, ApiHttpClient

logger = logging.getLogger(__name__)


def build_mcp_server(api_client: ApiHttpClient) -> FastMCP:
    """Собрать MCP-сервер (streamable HTTP, эндпоинт /mcp).

    MCP-app — КОРНЕВОЕ ASGI-приложение: uvicorn запускает его lifespan
    (task group session manager). Mount'ом под FastAPI поднимать
    нельзя: lifespan под-приложения не выполняется.
    """

    server = FastMCP(
        "medovaya-api",
        instructions=(
            "API пасеки «Медовая слобода»: каталог сортов мёда с ценами "
            "и приём заявок. create_order создаёт заявку на доставку; "
            "оплата при получении."
        ),
        streamable_http_path="/mcp",
    )

    @server.tool()
    async def list_honeys() -> str:
        """Список сортов мёда с ценами (id, название, происхождение, цена за 500 г и 1 кг)."""
        try:
            honeys = await api_client.list_honeys()
        except ApiError as error:
            raise RuntimeError(
                f"Не удалось получить каталог сортов: {error.detail}"
            ) from error
        except httpx.HTTPError as error:
            raise RuntimeError(
                f"Основной бэкенд недоступен: {error.__class__.__name__}"
            ) from error
        return json.dumps(honeys, ensure_ascii=False)

    @server.tool()
    async def create_order(
        name: str,
        phone: str,
        honey: str,
        comment: str = "",
    ) -> str:
        """Создать заявку на мёд: имя, телефон (+7 ...), сорт (название или «несколько сортов»).

        Возвращает номер заявки (id) и время создания. Оплата — при получении.
        """
        try:
            order = await api_client.create_order(
                name=name, phone=phone, honey=honey, comment=comment
            )
        except ApiError as error:
            # 422 — неверный телефон/поля: LLM сможет попросить уточнить данные.
            raise RuntimeError(
                f"Заявка не создана: {error.detail.strip()}"
            ) from error
        except httpx.HTTPError as error:
            raise RuntimeError(
                f"Не удалось создать заявку: основной бэкенд недоступен "
                f"({error.__class__.__name__})"
            ) from error
        return json.dumps(
            {"id": str(order.get("id", "")), "created_at": order.get("created_at")},
            ensure_ascii=False,
        )

    return server
