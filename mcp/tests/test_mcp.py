"""Тесты MCP-сервера: initialize → tools/list → tools/call.

Настоящий MCP-клиент (SDK) поверх httpx.ASGITransport — сеть не нужна.
Lifespan приложения (session manager) включён в фабрике из conftest.
"""

import asyncio
import json

import httpx
from fastapi.testclient import TestClient
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

from app.api_client import ApiHttpClient
from app.main import create_app
from conftest import make_mcp_client_factory

MCP_URL = "http://mcp/mcp"


async def _session(factory, run) -> None:
    """Один сеанс MCP: initialize + произвольные шаги run(session)."""
    async with streamablehttp_client(MCP_URL, httpx_client_factory=factory) as (
        read_stream,
        write_stream,
        _get_session_id,
    ):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            await run(session)


def _text(result) -> str:
    return "".join(
        block.text for block in result.content if getattr(block, "text", None)
    ).strip()


def test_tools_list(mcp_client_factory):
    async def run(session):
        tools = await session.list_tools()
        assert {tool.name for tool in tools.tools} == {"create_order", "list_honeys"}
        create_order = next(t for t in tools.tools if t.name == "create_order")
        assert set(create_order.inputSchema["properties"]) == {
            "name",
            "phone",
            "honey",
            "comment",
        }
        assert set(create_order.inputSchema["required"]) == {"name", "phone", "honey"}

    asyncio.run(_session(mcp_client_factory, run))


def test_list_honeys(mcp_client_factory):
    async def run(session):
        result = await session.call_tool("list_honeys", {})
        assert not result.isError
        honeys = json.loads(_text(result))
        assert len(honeys) == 4
        by_id = {honey["id"]: honey for honey in honeys}
        assert by_id["linden"]["price500"] == 550
        assert by_id["linden"]["price1000"] == 990
        assert by_id["linden"]["badge"] == "Хит"
        assert by_id["pine"]["price500"] == 420

    asyncio.run(_session(mcp_client_factory, run))


def test_create_order_ok(mcp_client_factory, api_app):
    async def run(session):
        result = await session.call_tool(
            "create_order",
            {"name": "Иван", "phone": "+7 900 123-45-67", "honey": "Липовый"},
        )
        assert not result.isError
        order = json.loads(_text(result))
        assert order["id"] == "11111111-2222-3333-4444-555555555555"
        # Данные дошли до «основного бэкенда» (мок api/).
        assert api_app.state.orders[0]["phone"] == "+7 900 123-45-67"
        assert api_app.state.orders[0]["honey"] == "Липовый"

    asyncio.run(_session(mcp_client_factory, run))


def test_create_order_invalid_phone_is_error(mcp_client_factory):
    async def run(session):
        result = await session.call_tool(
            "create_order", {"name": "Иван", "phone": "12345", "honey": "Липовый"}
        )
        assert result.isError
        assert "телефон" in _text(result).lower()

    asyncio.run(_session(mcp_client_factory, run))


def test_api_down_tools_return_error():
    """api/ недоступен (отказ соединения) → isError с читаемым текстом."""

    def refused(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    api_client = ApiHttpClient(
        httpx.AsyncClient(transport=httpx.MockTransport(refused), base_url="http://api-mock")
    )
    app = create_app(api_client=api_client)
    factory = make_mcp_client_factory(app)

    async def run(session):
        result = await session.call_tool(
            "create_order", {"name": "Иван", "phone": "+7 900 123-45-67", "honey": "Липовый"}
        )
        assert result.isError
        assert "недоступен" in _text(result).lower()

        result = await session.call_tool("list_honeys", {})
        assert result.isError
        assert "недоступен" in _text(result).lower()

    asyncio.run(_session(factory, run))


def test_health_and_ready(mcp_app):
    with TestClient(mcp_app) as client:
        assert client.get("/health").json() == {"status": "ok"}
        ready = client.get("/health/ready")
        assert ready.status_code == 200
        assert ready.json() == {"status": "ready"}


def test_ready_503_when_api_down():
    def refused(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    app = create_app(
        api_client=ApiHttpClient(
            httpx.AsyncClient(transport=httpx.MockTransport(refused), base_url="http://api-mock")
        )
    )
    with TestClient(app) as client:
        assert client.get("/health").json() == {"status": "ok"}
        response = client.get("/health/ready")
        assert response.status_code == 503
        assert "api" in response.json()["detail"]