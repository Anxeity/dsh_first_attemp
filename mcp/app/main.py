"""Фабрика приложения модуля mcp/.

MCP-app (FastMCP.streamable_http_app()) — КОРНЕВОЕ ASGI-приложение:
uvicorn запускает его lifespan (task group session manager).
Mount'ом под FastAPI поднимать нельзя: lifespan под-приложения не
выполняется (RuntimeError: «Task group is not initialized»).
Роуты /health и /health/ready добавляются в то же приложение.

create_app(api_client) позволяет тестам подставить httpx-клиент над
ASGITransport/MockTransport (сеть не нужна) — паттерн api/ и widget/.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

import httpx
from starlette.routing import Route

from app import config as app_config
from app.api_client import ApiHttpClient
from app.health import make_health_routes
from app.mcp_server import build_mcp_server

if TYPE_CHECKING:
    from starlette.applications import Starlette


def create_app(api_client: ApiHttpClient | None = None) -> "Starlette":
    settings = app_config.get_settings()
    if api_client is None:
        # Продакшен: реальный httpx-клиент к api/. Живёт всё время
        # процесса (открывается uvicorn'ом), явное закрытие не нужно.
        http_client = httpx.AsyncClient(
            base_url=settings.api_base_url, timeout=settings.api_timeout
        )
        api_client = ApiHttpClient(http_client)

    mcp_server = build_mcp_server(api_client)
    app = mcp_server.streamable_http_app()

    health, ready = make_health_routes(api_client)
    app.routes.append(Route("/health", endpoint=health))
    app.routes.append(Route("/health/ready", endpoint=ready))

    logging.basicConfig(level=settings.log_level.upper())
    logging.getLogger(__name__).info(
        "mcp ready: api=%s, endpoint=/%s",
        settings.api_base_url,
        mcp_server.settings.streamable_http_path,
    )
    return app


app = create_app()
