"""Эндпоинты liveness/readiness.

Встраиваются в MCP-app (Starlette, см. app/main.py). Readiness —
только когда основной бэкенд api/ доступен: без него инструменты
MCP бессмысленны.
"""

import logging

from starlette.responses import JSONResponse

from app.api_client import ApiHttpClient

logger = logging.getLogger(__name__)


def make_health_routes(api_client: ApiHttpClient):
    """Starlette-роуты /health и /health/ready.

    Starlette'овские Route не конвертят dict — возвращаем JSONResponse
    явно.
    """

    async def health(_request) -> JSONResponse:
        return JSONResponse({"status": "ok"})

    async def ready(_request) -> JSONResponse:
        if await api_client.ready():
            return JSONResponse(status_code=200, content={"status": "ready"})
        return JSONResponse(
            status_code=503, content={"detail": "api unavailable"}
        )

    return health, ready

