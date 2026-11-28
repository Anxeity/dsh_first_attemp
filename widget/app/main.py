"""Фабрика приложения модуля консультации (виджет).

create_app(settings, llm, kb, mcp_client) позволяет тестам подставить
мок LLM-клиента (httpx.MockTransport), собственную базу знаний и
MCP-клиент — без сети и инфраструктуры.
"""

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import config as app_config
from app.chat.llm import LlmClient
from app.chat.router import router as chat_router
from app.chat.service import ChatService
from app.health import router as health_router
from app.orders.mcp_client import McpOrderClient
from app.rag.base import KnowledgeBase
from app.rag.embedder import make_embedder
from app.rag.loader import load_knowledge
from app.rag.store import InMemoryKnowledgeStore

logger = logging.getLogger(__name__)


def create_app(
    settings: app_config.Settings | None = None,
    llm: LlmClient | None = None,
    kb: KnowledgeBase | None = None,
    mcp_client: McpOrderClient | None = None,
) -> FastAPI:
    settings = settings or app_config.get_settings()

    if kb is None:
        # База знаний статична: индекс строится один раз при старте.
        kb = InMemoryKnowledgeStore(make_embedder(settings))
        kb.index_documents(load_knowledge(settings.knowledge_dir))
        logger.info("база знаний загружена: %d чанков", len(kb))

    llm = llm or LlmClient(settings)
    mcp_client = mcp_client or McpOrderClient(settings)

    app = FastAPI(
        title="Медовая слобода — API консультанта",
        version="1.0.0",
        description=(
            "Модуль консультации клиентов: RAG по базе знаний пасеки + "
            "генерация ответов локальной LLM (OpenAI-совместимый сервер) "
            "+ создание заказов через MCP (модуль mcp/ → REST api/)."
        ),
    )
    app.state.settings = settings
    app.state.llm = llm
    app.state.mcp_client = mcp_client
    app.state.chat_service = ChatService(llm, kb, settings, mcp_client=mcp_client)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health_router)
    app.include_router(chat_router, prefix="/api/v1")

    logging.basicConfig(level=settings.log_level.upper())
    return app


app = create_app()
