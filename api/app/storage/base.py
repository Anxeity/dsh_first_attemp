"""Интерфейс репозитория — независим от СУБД.

Сюда не подглядывает слой API: он работает только с этим протоколом.
Благодаря этому тесты ходят в SQLite in-memory, а продакшен — в PostgreSQL.
"""

import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol


@dataclass(slots=True)
class NewOrder:
    """Данные для создания заявки."""

    name: str
    phone: str
    honey: str
    comment: str | None


@dataclass(slots=True)
class CreatedOrder:
    """Результат создания заявки."""

    id: uuid.UUID
    created_at: datetime


class OrderRepository(Protocol):
    """Контракт хранилища заявок."""

    def create(self, order: NewOrder) -> CreatedOrder:
        """Сохранить заявку и вернуть её идентификатор и время создания."""
        ...

    def ping(self) -> None:
        """Бросить исключение, если СУБД недоступна (readiness-проба)."""
        ...
