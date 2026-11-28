"""Pydantic-схемы каталога сортов мёда (GET /api/v1/honeys).

Имена полей совпадают с типом Honey в web/src/lib/content.ts —
фронтенд использует один и тот же формат (таблица honeys в БД —
единственный источник данных для заказов).
"""

from typing import Optional

from pydantic import BaseModel, Field


class HoneyRead(BaseModel):
    """Сорт мёда со стоимостью."""

    id: str = Field(description="Канонический идентификатор сорта (например, linden)")
    name: str = Field(description="Название сорта")
    origin: str = Field(description="Происхождение (с чего и когда собран)")
    description: str = Field(description="Описание")
    price500: int = Field(description="Цена за 500 г, ₽")
    price1000: int = Field(description="Цена за 1000 г, ₽")
    color: str = Field(description="Hex-цвет для UI")
    badge: Optional[str] = Field(default=None, description="Бейдж (например, «Хит»)")