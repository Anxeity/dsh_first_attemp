"""Pydantic-схемы эндпоинта приёма заявок."""

import re
import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, field_validator


def normalize_phone(value: str) -> str:
    """Нормализовать телефон к формату +7XXXXXXXXXX.

    Принимает 10 или 11 цифр: +7…, 7…, 8… (со скобками, пробелами, дефисами).
    """
    digits = re.sub(r"\D", "", value)
    if len(digits) == 11 and digits.startswith("8"):
        digits = f"7{digits[1:]}"
    if len(digits) == 10:
        digits = f"7{digits}"
    if len(digits) == 11 and digits.startswith("7"):
        return f"+{digits}"
    raise ValueError("Телефон должен содержать 10 или 11 цифр (с кодом страны 7)")


class OrderCreate(BaseModel):
    """Входящая заявка с сайта."""

    name: str = Field(min_length=2, max_length=100, description="Имя клиента")
    phone: str = Field(
        min_length=5,
        max_length=30,
        description="Телефон, например: +7 900 000-00-00",
    )
    honey: str = Field(min_length=2, max_length=100, description="Сорт мёда")
    comment: Optional[str] = Field(
        default=None, max_length=500, description="Комментарий (необязательно)"
    )

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        return normalize_phone(value)


class OrderRead(BaseModel):
    """Ответ на успешный приём заявки."""

    id: uuid.UUID
    created_at: datetime
