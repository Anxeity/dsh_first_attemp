"""Тестовое окружение модуля mcp/.

Без сети и без БД: основной бэкенд api/ — FastAPI-мок через
httpx.ASGITransport; MCP — настоящий клиент (streamablehttp_client +
ClientSession) поверх ASGITransport к реальному приложению mcp/.
Lifespan корневого приложения (session manager) запускается в тестах
вручную через app.router.lifespan_context(app): httpx.ASGITransport
lifespan не выполняет (в продакшене это делает uvicorn).
"""

from __future__ import annotations

import re
from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, Any

import httpx
import pytest
from fastapi import FastAPI
from fastapi.responses import JSONResponse

from app.api_client import ApiHttpClient
from app.main import create_app

if TYPE_CHECKING:
    from starlette.applications import Starlette

# Каталог = сид миграции 0002 (данные web/src/lib/content.ts).
HONEYS: list[dict[str, Any]] = [
    {
        "id": "linden",
        "name": "Липовый",
        "origin": "с липовых бров, май",
        "description": "Янтарный, с ароматом липового цвета и мягким послевкусием.",
        "price500": 550,
        "price1000": 990,
        "color": "#f5b301",
        "badge": "Хит",
    },
    {
        "id": "acacia",
        "name": "Акациевый",
        "origin": "с белой акации, апрель",
        "description": "Лёгкий, светлый, почти прозрачный.",
        "price500": 590,
        "price1000": 1050,
        "color": "#ffd97d",
        "badge": None,
    },
    {
        "id": "buckwheat",
        "name": "Гречишный",
        "origin": "с гречишных полей, август",
        "description": "Тёмный, насыщенный, с карамельной горчинкой.",
        "price500": 490,
        "price1000": 870,
        "color": "#8a5a2b",
        "badge": None,
    },
    {
        "id": "pine",
        "name": "Сосновый",
        "origin": "с соснового бора, июль",
        "description": "Сборный бор: сосна, мох, хвоя.",
        "price500": 420,
        "price1000": 740,
        "color": "#c98a2b",
        "badge": None,
    },
]
PHONE_RE = re.compile(r"^\+7\s?\d{3}\s?\d{3}[- ]?\d{2}[- ]?\d{2}$")


def make_api_app() -> FastAPI:
    """Мок основного бэкенда api/: readiness, каталог, заявки."""
    orders: list[dict[str, Any]] = []
    app = FastAPI()

    @app.get("/health/ready")
    def ready() -> dict[str, str]:
        return {"status": "ready"}

    @app.get("/api/v1/honeys")
    def get_honeys() -> list[dict[str, Any]]:
        return HONEYS

    @app.post("/api/v1/orders", status_code=201)
    def create_order(payload: dict[str, Any]) -> JSONResponse:
        name = str(payload.get("name", "")).strip()
        phone = str(payload.get("phone", "")).strip()
        honey = str(payload.get("honey", "")).strip()
        if not name or not honey:
            return JSONResponse(
                status_code=422, content={"detail": "name и honey обязательны"}
            )
        if not PHONE_RE.match(phone):
            return JSONResponse(
                status_code=422,
                content={"detail": "Неверный формат телефона (ожидается +7 XXX XXX-XX-XX)"},
            )
        orders.append({"name": name, "phone": phone, "honey": honey, "comment": payload.get("comment")})
        return JSONResponse(
            status_code=201,
            content={"id": "11111111-2222-3333-4444-555555555555", "created_at": "2026-11-28T12:00:00"},
        )

    app.state.orders = orders
    return app


def make_mcp_client_factory(app: Starlette) -> Any:
    """httpx_client_factory для streamablehttp_client.

    ASGITransport к приложению mcp/ + ручной запуск lifespan
    (аналог действия uvicorn в тестах).
    """

    @asynccontextmanager
    async def factory(**kwargs: Any):
        async with app.router.lifespan_context(app):
            transport = httpx.ASGITransport(app=app)
            client = httpx.AsyncClient(transport=transport, base_url="http://mcp")
            try:
                yield client
            finally:
                await client.aclose()

    return factory


@pytest.fixture()
def api_app() -> FastAPI:
    return make_api_app()


@pytest.fixture()
def mcp_app(api_app) -> Starlette:
    """Приложение mcp/ (корневой MCP-app) с REST-клиентом к моку api/."""
    transport = httpx.ASGITransport(app=api_app)
    client = httpx.AsyncClient(transport=transport, base_url="http://api-mock")
    return create_app(api_client=ApiHttpClient(client))


@pytest.fixture()
def mcp_client_factory(mcp_app):
    return make_mcp_client_factory(mcp_app)
