"""Логика консультации: RAG → промпт → LLM → ответ с источниками."""

import logging

from app.chat.llm import LlmClient
from app.chat.prompts import build_messages
from app.chat.schemas import ChatReply, ChatRequest, ChatSource
from app.config import Settings
from app.rag.base import KnowledgeBase

logger = logging.getLogger(__name__)


class ChatService:
    """Связывает базу знаний (RAG) и LLM-клиент."""

    def __init__(self, llm: LlmClient, kb: KnowledgeBase, settings: Settings):
        self._llm = llm
        self._kb = kb
        self._settings = settings

    @property
    def kb(self) -> KnowledgeBase:
        """База знаний (используется /health/ready)."""
        return self._kb

    async def answer(self, request: ChatRequest) -> ChatReply:
        """Отвечает на вопрос: поиск по базе знаний → генерация через LLM."""
        sources = self._kb.search(request.message, k=self._settings.rag_top_k)
        logger.info(
            "chat: question=%r, sources=%d, model=%s",
            request.message[:80],
            len(sources),
            self._settings.llm_model,
        )
        messages = build_messages(sources, request)
        reply = await self._llm.complete(messages)
        return ChatReply(
            reply=reply,
            sources=[
                ChatSource(title=s.title, excerpt=s.excerpt, score=s.score)
                for s in sources
            ],
            model=self._settings.llm_model,
        )
