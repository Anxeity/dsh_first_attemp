"""Логика консультации: RAG → промпт → LLM (с tool-calling) → ответ.

Тулл-цикл (создание заказа): LLM возвращает tool_calls → вызов
выполняется через MCP (модуль mcp/ → REST api/) → результат уходит
LLM сообщением role="tool" → LLM продолжает диалог (макс. 5 раундов).
Ошибки MCP возвращаются в диалог как текст — LLM сам предложит
пользователю альтернативу (форма на сайте), чат не падает.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from app.chat.llm import Completion, LlmClient, ToolCall
from app.chat.prompts import build_messages
from app.chat.schemas import ChatReply, ChatRequest, ChatSource
from app.config import Settings
from app.orders.mcp_client import McpOrderClient, McpToolError, McpUnavailableError
from app.orders.tools import MCP_TOOL_NAMES, TOOLS
from app.rag.base import KnowledgeBase

logger = logging.getLogger(__name__)

MAX_TOOL_ROUNDS = 5
FALLBACK_REPLY = (
    "Не удалось завершить запрос — попробуйте ещё раз или оформите заказ "
    "через форму на сайте, а также позвоните нам."
)


class ChatService:
    """Связывает базу знаний (RAG), LLM-клиент и MCP-клиент."""

    def __init__(
        self,
        llm: LlmClient,
        kb: KnowledgeBase,
        settings: Settings,
        mcp_client: McpOrderClient | None = None,
    ):
        self._llm = llm
        self._kb = kb
        self._settings = settings
        self._mcp = mcp_client

    @property
    def kb(self) -> KnowledgeBase:
        """База знаний (используется /health/ready)."""
        return self._kb

    def _tools_enabled(self) -> bool:
        return self._settings.enable_tool_calling and self._mcp is not None

    async def answer(self, request: ChatRequest) -> ChatReply:
        """Отвечает на вопрос: RAG → LLM (по возможности — с инструментами)."""
        sources = self._kb.search(request.message, k=self._settings.rag_top_k)
        logger.info(
            "chat: question=%r, sources=%d, model=%s, tools=%s",
            request.message[:80],
            len(sources),
            self._settings.llm_model,
            self._tools_enabled(),
        )
        messages = build_messages(
            sources, request, tools_enabled=self._tools_enabled()
        )
        tools = TOOLS if self._tools_enabled() else None
        reply = ""
        for _round in range(MAX_TOOL_ROUNDS):
            completion = await self._llm.complete(messages, tools=tools)
            reply = completion.content
            if not completion.tool_calls:
                break
            messages = self._append_assistant_tool_calls(messages, completion)
            for tool_call in completion.tool_calls:
                tool_result = await self._run_tool(tool_call)
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": tool_result,
                    }
                )
        if not reply:
            reply = FALLBACK_REPLY
        return ChatReply(
            reply=reply,
            sources=[
                ChatSource(title=s.title, excerpt=s.excerpt, score=s.score)
                for s in sources
            ],
            model=self._settings.llm_model,
        )

    @staticmethod
    def _append_assistant_tool_calls(
        messages: list[dict[str, Any]], completion: Completion
    ) -> list[dict[str, Any]]:
        """Добавляет в диалог assistant-сообщение с tool_calls (формат OpenAI)."""
        return messages + [
            {
                "role": "assistant",
                "content": completion.content or None,
                "tool_calls": [
                    {
                        "id": tool_call.id,
                        "type": "function",
                        "function": {
                            "name": tool_call.name,
                            "arguments": json.dumps(
                                tool_call.arguments, ensure_ascii=False
                            ),
                        },
                    }
                    for tool_call in completion.tool_calls
                ],
            }
        ]

    async def _run_tool(self, tool_call: ToolCall) -> str:
        """Исполнить инструмент через MCP; ошибки — человекочитаемый текст."""
        if tool_call.name not in MCP_TOOL_NAMES:
            logger.warning("chat: неизвестный инструмент %r от LLM", tool_call.name)
            return "Неизвестный инструмент. Используйте list_honeys или create_order."
        try:
            return await self._mcp.call_tool(tool_call.name, tool_call.arguments)
        except McpToolError as error:
            logger.warning(
                "chat: MCP-инструмент %s отклонён: %s", tool_call.name, error.message
            )
            return (
                f"Инструмент {tool_call.name} вернул ошибку: {error.message}. "
                "Если данные неверны — попросите клиента их уточнить и повторите."
            )
        except McpUnavailableError as error:
            logger.warning("chat: MCP недоступен: %s", error)
            return (
                "MCP-сервер недоступен — создать заказ через чат не удалось. "
                "Скажите клиенту, что заказ можно оформить через форму на сайте "
                "(кнопка «Заказать мёд») или позвонить нам."
            )
