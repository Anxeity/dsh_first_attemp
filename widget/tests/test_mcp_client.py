"""Тесты MCP-клиента (McpOrderClient): настоящий протокол MCP поверх
фейкового FastMCP-сервера (httpx.ASGITransport — сеть не нужна).

FastMCP-app — КОРНЕВОЕ приложение (mount'ом под FastAPI поднимать
нельзя: lifespan под-приложения не выполняется). В тестах lifespan
(session manager) запускаем вручную через app.router.lifespan_context(app).
"""

import asyncio
import json
from typing import TYPE_CHECKING

import httpx
import pytest
from mcp.server.fastmcp import FastMCP

from app.config import Settings
from app.orders.mcp_client import McpOrderClient, McpToolError

if TYPE_CHECKING:
    from starlette.applications import Starlette

HONEYS = [
    {"id": "linden", "name": "Липовый", "price500": 550, "price1000": 990},
    {"id": "pine", "name": "Сосновый", "price500": 420, "price1000": 740},
]


def make_fake_mcp_app() -> tuple["Starlette", list[dict]]:
    """Фейковый MCP-сервер (настоящий FastMCP, корневой app): эндпоинт /mcp."""
    server = FastMCP("fake-mcp", streamable_http_path="/mcp")
    orders: list[dict] = []

    @server.tool()
    async def list_honeys() -> str:
        """Список сортов мёда с ценами."""
        return json.dumps(HONEYS, ensure_ascii=False)

    @server.tool()
    async def create_order(name: str, phone: str, honey: str, comment: str = "") -> str:
        """Создать заявку на мёд."""
        if not phone.startswith("+7"):
            raise ValueError("Неверный формат телефона (ожидается +7 XXX XXX-XX-XX)")
        orders.append({"name": name, "phone": phone, "honey": honey, "comment": comment})
        return json.dumps({"id": "order-123", "created_at": "2026-11-28T12:00:00"}, ensure_ascii=False)

    return server.streamable_http_app(), orders


def make_settings() -> Settings:
    return Settings(
        _env_file=None, env="test", mcp_url="http://fake-mcp/mcp", mcp_timeout=10.0
    )


def test_call_tool_success():
    app, orders = make_fake_mcp_app()
    client = httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://fake-mcp"
    )

    async def scenario() -> None:
        async with app.router.lifespan_context(app):
            mcp = McpOrderClient(make_settings(), client=client)
            text = await mcp.call_tool(
                "create_order",
                {"name": "Иван", "phone": "+7 900 123-45-67", "honey": "Липовый"},
            )
            data = json.loads(text)
            assert data["id"] == "order-123"
            assert orders[0]["phone"] == "+7 900 123-45-67"
            text = await mcp.call_tool("list_honeys", {})
            assert len(json.loads(text)) == 2

    asyncio.run(scenario())


def test_call_tool_is_error():
    """isError от MCP (инструмент бросил исключение) → McpToolError."""
    app, _orders = make_fake_mcp_app()
    client = httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://fake-mcp"
    )

    async def scenario() -> None:
        async with app.router.lifespan_context(app):
            mcp = McpOrderClient(make_settings(), client=client)
            with pytest.raises(McpToolError) as exc_info:
                await mcp.call_tool(
                    "create_order", {"name": "Иван", "phone": "123", "honey": "Липовый"}
                )
            assert "телефон" in str(exc_info.value).lower()

    asyncio.run(scenario())


def test_unreachable_server():
    """Отказ соединения → McpUnavailableError."""
    client = httpx.AsyncClient(
        transport=httpx.MockTransport(
            lambda request: (_ for _ in ()).throw(
                httpx.ConnectError("connection refused", request=request)
            )
        ),
        base_url="http://fake-mcp",
    )

    async def scenario() -> None:
        from app.orders.mcp_client import McpUnavailableError

        mcp = McpOrderClient(make_settings(), client=client)
        with pytest.raises(McpUnavailableError):
            await mcp.call_tool("list_honeys", {})

    asyncio.run(scenario())
