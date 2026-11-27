"""POST /api/v1/chat — вопрос к консультанту (RAG + локальная LLM)."""

import logging

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse

from app.chat.llm import LlmBadResponse, LlmUnavailable
from app.chat.schemas import ChatReply, ChatRequest, ErrorResponse
from app.chat.service import ChatService
from app.deps import get_chat_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post(
    "",
    response_model=ChatReply,
    summary="Вопрос консультанту",
    description=(
        "Обрабатывает вопрос клиента: RAG-поиск по базе знаний пасеки, "
        "генерация ответа локальной LLM (OpenAI-совместимый сервер). "
        "502 — LLM отклонил запрос, 503 — LLM недостижим."
    ),
    responses={
        502: {"description": "LLM-сервер отклонил запрос", "model": ErrorResponse},
        503: {"description": "LLM-сервер недостижим", "model": ErrorResponse},
    },
)
async def chat(
    body: ChatRequest,
    service: ChatService = Depends(get_chat_service),
) -> ChatReply | JSONResponse:
    try:
        return await service.answer(body)
    except LlmUnavailable as exc:
        logger.warning("chat: LLM недостижим: %s", exc)
        return JSONResponse(
            status_code=503,
            content={
                "detail": "Консультант временно недоступен. Попробуйте позже или позвоните нам."
            },
        )
    except LlmBadResponse as exc:
        logger.error("chat: ошибка LLM: %s", exc)
        return JSONResponse(status_code=502, content={"detail": f"Ошибка LLM-сервера: {exc}"})
