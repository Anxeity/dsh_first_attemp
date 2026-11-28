"""Интерфейс репозитория — независим от СУБД.

Сюда не подглядывает слой API: он работает только с этим протоколом.
Благодаря этому тесты ходят в SQLite in-memory, а продакшен — в PostgreSQL.
"""

from __future__ import annotations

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


@dataclass(slots=True)
class HoneyRecord:
    """Каталожная запись сорта мёда."""

    id: str
    name: str
    origin: str
    description: str
    price_500: int
    price_1000: int
    color: str
    badge: str | None


class OrderRepository(Protocol):
    """Контракт хранилища заявок."""

    def create(self, order: NewOrder) -> CreatedOrder:
        """Сохранить заявку и вернуть её идентификатор и время создания."""
        ...

    def ping(self) -> None:
        """Бросить исключение, если СУБД недоступна (readiness-проба)."""
        ...


class HoneyRepository(Protocol):
    """Контракт хранилища каталога сортов мёда (таблица honeys)."""

    def list(self) -> list[HoneyRecord]:
        """Все сорта, отсортированные по возрастанию цены за 500 г."""
        ...

    def upsert(self, records: list[HoneyRecord]) -> None:
        """Идемпотентно сохранить каталог (сид миграции 0002, тесты)."""
        ...
