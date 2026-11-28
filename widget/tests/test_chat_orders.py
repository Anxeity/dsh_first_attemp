"""Тесты создания заказа через tool-calling (ChatService + MCP-клиент).

LLM — скриптованный (httpx.MockTransport): первый раунд возвращает
tool_calls, второй — финальный ответ; MCP-клиент — фейк (DI).
"""

import asyncio
import json
from typing import Any

import httpx

from app.chat.llm import LlmClient
from app.chat.schemas import ChatRequest
from app.chat.service import ChatService
from app.config import Settings
from app.orders.mcp_client import McpToolError, McpUnavailableError

HONEYS = [{"id": "linden", "name": "Липовый", "price500": 550, "price1000": 990}]


class FakeMcpClient:
    """Фейк McpOrderClient (DI): фиксирует вызовы, настраиваемые ошибки."""

    def __init__(self, fail: Exception | None = None) -> None:
        self.calls: list[tuple[str, dict]] = []
        self.fail = fail

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> str:
        self.calls.append((name, arguments))
        if self.fail is not None:
            raise self.fail
        if name == "list_honeys":
            return json.dumps(HONEYS, ensure_ascii=False)
        if name == "create_order":
            return json.dumps(
                {"id": "order-123", "created_at": "2026-11-28T12:00:00"},
                ensure_ascii=False,
            )
        raise McpToolError(name, "неизвестный инструмент")


def make_settings(**overrides: Any) -> Settings:
    base: dict[str, Any] = dict(
        _env_file=None,
        env="test",
        llm_base_url="http://llm.test/v1",
        llm_model="test-model",
        enable_tool_calling=True,
    )
    base.update(overrides)
    return Settings(**base)


def make_llm(handler) -> LlmClient:
    return LlmClient(
        make_settings(),
        client=httpx.AsyncClient(transport=httpx.MockTransport(handler)),
    )


def _llm_response(message: dict) -> httpx.Response:
    return httpx.Response(
        200,
        json={
            "id": "chatcmpl-tool",
            "object": "chat.completion",
            "model": "test-model",
            "choices": [{"index": 0, "message": message, "finish_reason": "stop"}],
        },
    )


def _tool_call_response() -> dict:
    """Первый раунд: LLM просит вызвать create_order."""
    return {
        "role": "assistant",
        "content": "",
        "tool_calls": [
            {
                "id": "call_1",
                "type": "function",
                "function": {
                    "name": "create_order",
                    "arguments": json.dumps(
                        {
                            "name": "Иван",
                            "phone": "+7 900 123-45-67",
                            "honey": "Липовый",
                        },
                        ensure_ascii=False,
                    ),
                },
            }
        ],
    }


def test_order_created_via_tool_calling(kb):
    """Полный цикл: tool_call → MCP → результат в role=tool → финальный ответ."""
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        payload = json.loads(request.content.decode("utf-8"))
        if not any(m.get("role") == "tool" for m in payload["messages"]):
            return _llm_response(_tool_call_response())
        return _llm_response(
            {
                "role": "assistant",
                "content": "Заказ создан: order-123. Оплата при получении.",
            }
        )

    mcp = FakeMcpClient()
    service = ChatService(make_llm(handler), kb, make_settings(), mcp_client=mcp)
    reply = asyncio.run(service.answer(ChatRequest(message="Хочу заказать мёд")))

    assert "order-123" in reply.reply
    # Инструмент выполнен ровно один раз с корректными аргументами.
    assert mcp.calls == [
        ("create_order", {"name": "Иван", "phone": "+7 900 123-45-67", "honey": "Липовый"})
    ]
    # Первый запрос LLM — с определениями инструментов и правилами заказа.
    first = json.loads(calls[0].content.decode("utf-8"))
    assert {t["function"]["name"] for t in first["tools"]} == {
        "create_order",
        "list_honeys",
    }
    assert "create_order" in first["messages"][0]["content"]
    # Второй запрос содержит результат инструмента (role=tool).
    second = json.loads(calls[1].content.decode("utf-8"))
    tool_messages = [m for m in second["messages"] if m["role"] == "tool"]
    assert len(tool_messages) == 1
    assert "order-123" in tool_messages[0]["content"]
    assert tool_messages[0]["tool_call_id"] == "call_1"


def test_list_honeys_tool(kb):
    """list_honeys: результат MCP возвращается LLM в role=tool."""
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        payload = json.loads(request.content.decode("utf-8"))
        if not any(m.get("role") == "tool" for m in payload["messages"]):
            return _llm_response(
                {
                    "role": "assistant",
                    "content": "",
                    "tool_calls": [
                        {
                            "id": "call_9",
                            "type": "function",
                            "function": {"name": "list_honeys", "arguments": "{}"},
                        }
                    ],
                }
            )
        return _llm_response(
            {"role": "assistant", "content": "Липовый — 550 ₽ за 500 г, 990 ₽ за килограмм."}
        )

    mcp = FakeMcpClient()
    service = ChatService(make_llm(handler), kb, make_settings(), mcp_client=mcp)
    reply = asyncio.run(service.answer(ChatRequest(message="Сколько стоит липовый?")))

    assert mcp.calls[0] == ("list_honeys", {})
    assert "550" in reply.reply
    second = json.loads(calls[1].content.decode("utf-8"))
    tool_messages = [m for m in second["messages"] if m["role"] == "tool"]
    assert json.loads(tool_messages[0]["content"])[0]["price500"] == 550


def test_tool_error_returned_to_llm(kb):
    """McpToolError (неверный телефон) — текст ошибки в role=tool, чат 200."""
    mcp = FakeMcpClient(fail=McpToolError("create_order", "Неверный формат телефона"))

    def handler(request: httpx.Request) -> httpx.Response:
        payload = json.loads(request.content.decode("utf-8"))
        if not any(m.get("role") == "tool" for m in payload["messages"]):
            return _llm_response(_tool_call_response())
        return _llm_response(
            {"role": "assistant", "content": "Пожалуйста, уточните номер телефона."}
        )

    service = ChatService(make_llm(handler), kb, make_settings(), mcp_client=mcp)
    reply = asyncio.run(service.answer(ChatRequest(message="Закажи мёд")))
    assert "уточните" in reply.reply.lower() or "уточнить" in reply.reply.lower()


def test_mcp_unavailable_chat_does_not_fail(kb):
    """MCP недоступен → LLM предлагает форму сайта, чат отвечает 200."""
    mcp = FakeMcpClient(fail=McpUnavailableError("MCP-сервер недоступен"))

    def handler(request: httpx.Request) -> httpx.Response:
        payload = json.loads(request.content.decode("utf-8"))
        if not any(m.get("role") == "tool" for m in payload["messages"]):
            return _llm_response(_tool_call_response())
        return _llm_response(
            {
                "role": "assistant",
                "content": "Через чат не получилось — оформите заказ через форму на сайте.",
            }
        )

    service = ChatService(make_llm(handler), kb, make_settings(), mcp_client=mcp)
    reply = asyncio.run(service.answer(ChatRequest(message="Закажи мёд")))
    assert "сайт" in reply.reply.lower()


def test_tools_disabled_no_mcp_calls(kb):
    """enable_tool_calling=False: tools в запрос LLM не передаются, MCP не вызывается."""
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return _llm_response(
            {"role": "assistant", "content": "Цены смотрите на сайте, а также у консультанта."}
        )

    mcp = FakeMcpClient()
    service = ChatService(
        make_llm(handler), kb, make_settings(enable_tool_calling=False), mcp_client=mcp
    )
    reply = asyncio.run(service.answer(ChatRequest(message="Сколько стоит мёд?")))
    assert reply.reply
    assert mcp.calls == []
    assert "tools" not in json.loads(calls[0].content.decode("utf-8"))


def test_unknown_tool_from_llm(kb):
    """LLM вернул неизвестный инструмент — LLM получает текст об ошибке."""
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        payload = json.loads(request.content.decode("utf-8"))
        if not any(m.get("role") == "tool" for m in payload["messages"]):
            return _llm_response(
                {
                    "role": "assistant",
                    "content": "",
                    "tool_calls": [
                        {
                            "id": "call_x",
                            "type": "function",
                            "function": {"name": "delete_db", "arguments": "{}"},
                        }
                    ],
                }
            )
        return _llm_response(
            {"role": "assistant", "content": "Уточните, пожалуйста, детали заказа."}
        )

    mcp = FakeMcpClient()
    service = ChatService(make_llm(handler), kb, make_settings(), mcp_client=mcp)
    reply = asyncio.run(service.answer(ChatRequest(message="Что-нибудь")))
    assert mcp.calls == []  # фейк не вызывался — неизвестный инструмент
    assert "Уточните" in reply.reply
    second = json.loads(calls[1].content.decode("utf-8"))
    tool_messages = [m for m in second["messages"] if m["role"] == "tool"]
    assert "Неизвестный инструмент" in tool_messages[0]["content"]
