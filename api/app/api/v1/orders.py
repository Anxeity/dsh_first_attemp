"""Приём заявок — единственный бизнес-эндпоинт v1."""

import logging

from fastapi import APIRouter, Depends

from app.deps import get_repository
from app.schemas.order import OrderCreate, OrderRead
from app.storage.base import NewOrder, OrderRepository

router = APIRouter(prefix="/orders", tags=["orders"])
logger = logging.getLogger(__name__)


@router.post("", response_model=OrderRead, status_code=201)
def create_order(
    payload: OrderCreate,
    repository: OrderRepository = Depends(get_repository),
) -> OrderRead:
    """Принять заявку с лендинга и сохранить её в базе данных.

    Успех: 201 {id, created_at}. Ошибки валидации: 422 (стандартный JSON).
    """
    created = repository.create(
        NewOrder(
            name=payload.name.strip(),
            phone=payload.phone,
            honey=payload.honey.strip(),
            comment=payload.comment.strip() if payload.comment else None,
        )
    )
    logger.info("Order %s accepted (phone normalized)", created.id)
    return OrderRead(id=created.id, created_at=created.created_at)
