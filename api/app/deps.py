"""Зависимости (FastAPI DI).

Репозиторий подставляется фабрикой create_app в app.state —
в продакшене это реализация над PostgreSQL, в тестах — в SQLite.
"""

from fastapi import Request

from app.storage.base import OrderRepository


def get_repository(request: Request) -> OrderRepository:
    return request.app.state.repository
