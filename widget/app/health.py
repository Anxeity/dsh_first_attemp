"""Health-пробы: liveness и readiness (LLM достижим, база знаний загружена)."""

import logging

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from app.chat.llm import LlmClient

logger = logging.getLogger(__name__)

router = APIRouter(tags=["health"])


@router.get("/health", summary="Liveness")
def liveness() -> dict[str, str]:
    """Жив ли процесс (без внешних зависимостей)."""
    return {"status": "ok"}


@router.get("/health/ready", summary="Readiness")
async def readiness(request: Request):
    """Готов ли виджет отвечать: LLM-сервер достижим и база знаний загружена.

    200 — всё ок; 503 — деградация (LLM down или пустой индекс).
    """
    llm: LlmClient = request.app.state.llm
    kb = request.app.state.chat_service.kb
    llm_ok = await llm.ping()
    docs_indexed = len(kb)
    if not llm_ok or docs_indexed == 0:
        logger.warning("readiness: llm=%s, docs_indexed=%d", llm_ok, docs_indexed)
        return JSONResponse(
            status_code=503,
            content={"status": "degraded", "llm": llm_ok, "docs_indexed": docs_indexed},
        )
    return {"status": "ok", "llm": llm_ok, "docs_indexed": docs_indexed}
