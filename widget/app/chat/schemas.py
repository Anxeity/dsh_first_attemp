"""Pydantic-схемы чата. Валидация — здесь, не в роутере (правило проекта)."""

from typing import Literal

from pydantic import BaseModel, Field, field_validator

MAX_MESSAGE_LENGTH = 500
MAX_HISTORY_MESSAGES = 12
MAX_HISTORY_CONTENT = 2000


class ChatHistoryMessage(BaseModel):
    """Одно сообщение истории диалога (от клиента)."""

    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=MAX_HISTORY_CONTENT)

    @field_validator("content")
    @classmethod
    def _content_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("content не может состоять из пробелов")
        return value


class ChatRequest(BaseModel):
    """Запрос к консультанту: вопрос + (опционально) история диалога."""

    message: str = Field(
        min_length=1,
        max_length=MAX_MESSAGE_LENGTH,
        description="Вопрос клиента (1–500 символов)",
        examples=["Какой мёд выбрать детям?"],
    )
    history: list[ChatHistoryMessage] = Field(
        default_factory=list,
        max_length=MAX_HISTORY_MESSAGES,
        description=(
            "Последние сообщения диалога (user/assistant), не более 12; "
            "больше — 422 (клиент сам шлёт окно истории)"
        ),
    )

    @field_validator("message")
    @classmethod
    def _message_not_blank(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("message не может состоять из пробелов")
        return stripped


class ChatSource(BaseModel):
    """Источник ответа из базы знаний (RAG)."""

    title: str = Field(description="Название документа")
    excerpt: str = Field(description="Фрагмент текста")
    score: float = Field(description="Сходство, 0..1", ge=0.0, le=1.0)


class ChatReply(BaseModel):
    """Ответ консультанта."""

    reply: str = Field(description="Ответ на вопрос")
    sources: list[ChatSource] = Field(
        default_factory=list,
        description="Источники из базы знаний (пусто, если ничего не найдено)",
    )
    model: str = Field(description="Модель LLM, сгенерировавшая ответ")


class ErrorResponse(BaseModel):
    """Ошибки 502/503 (LLM): detail — человекочитаемое описание."""

    detail: str
