"""Каталог сортов мёда — GET /api/v1/honeys.

Данные — в таблице honeys (сид — миграция 0002, значения из
web/src/lib/content.ts). Потребители: форма заказа лендинга
(выпадающий список сортов) и MCP-инструмент list_honeys (через REST).
"""

from fastapi import APIRouter, Depends

from app.deps import get_honey_repository
from app.schemas.honey import HoneyRead
from app.storage.base import HoneyRepository

router = APIRouter(prefix="/honeys", tags=["honeys"])


@router.get(
    "",
    response_model=list[HoneyRead],
    summary="Сорты мёда с ценами",
    description=(
        "Каталог сортов, отсортирован по возрастанию цены за 500 г "
        "(первый — самый дешёвый: «цены начинаются от 420 ₽»)."
    ),
)
def list_honeys(
    repository: HoneyRepository = Depends(get_honey_repository),
) -> list[HoneyRead]:
    """Возвратить каталог сортов мёда (цены за 500 г и 1000 г)."""
    return [
        HoneyRead(
            id=record.id,
            name=record.name,
            origin=record.origin,
            description=record.description,
            price500=record.price_500,
            price1000=record.price_1000,
            color=record.color,
            badge=record.badge,
        )
        for record in repository.list()
    ]