"""REST-клиент основного бэкенда api/.

Модуль mcp/ — протокольный адаптер: валидация (телефон), хранение
(PostgreSQL) и каталог сортов живут в api/. Здесь только HTTP-вызовы
и перевод ошибок в понятный для MCP-клиента вид.
"""

from typing import Any

import httpx

HONEYS_PATH = "/api/v1/honeys"
ORDERS_PATH = "/api/v1/orders"
READY_PATH = "/health/ready"


class ApiError(Exception):
    """Основной бэкенд ответил ошибкой."""

    def __init__(self, status_code: int, detail: str) -> None:
        self.status_code = status_code
        self.detail = detail
        super().__init__(f"api: {status_code} {detail}")


class ApiHttpClient:
    """Тонкая обёртка над httpx.AsyncClient к api/."""

    def __init__(self, client: httpx.AsyncClient) -> None:
        self._client = client

    async def list_honeys(self) -> list[dict[str, Any]]:
        """Каталог сортов с ценами (GET /api/v1/honeys)."""
        response = await self._client.get(HONEYS_PATH)
        if response.status_code >= 400:
            raise ApiError(response.status_code, response.text)
        return response.json()

    async def create_order(
        self,
        *,
        name: str,
        phone: str,
        honey: str,
        comment: str = "",
    ) -> dict[str, Any]:
        """Заявка (POST /api/v1/orders); 422 — неверный телефон/поля."""
        response = await self._client.post(
            ORDERS_PATH,
            json={"name": name, "phone": phone, "honey": honey, "comment": comment},
        )
        if response.status_code >= 400:
            raise ApiError(response.status_code, response.text)
        return response.json()

    async def ready(self) -> bool:
        """Готовность: основной бэкенд отвечает на /health/ready."""
        try:
            response = await self._client.get(READY_PATH)
        except httpx.HTTPError:
            return False
        return response.status_code == 200
