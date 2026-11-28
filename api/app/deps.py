"""Зависимости (FastAPI DI).

Репозитории подставляются фабрикой create_app в app.state —
в продакшене это реализации над PostgreSQL, в тестах — в SQLite.
"""

from fastapi import Request

from app.storage.base import HoneyRepository, OrderRepository


def get_repository(request: Request) -> OrderRepository:
    return request.app.state.repository


def get_honey_repository(request: Request) -> HoneyRepository:
    return request.app.state.honey_repository
