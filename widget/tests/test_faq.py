"""Тесты типовых вопросов (этап 4): RAG top-1 + фрагменты канонических ответов.

Канон Q&A — `widget_question.md` (корень репозитория, решение владельца —
см. plan/PLAN-ENRICH-RAG.md). Проверяется два уровня, офлайн
(без сети и инфраструктуры):

1. **RAG-поиск** — вопрос → search(k=3) возвращает ожидаемый документ
   top-1 (реальный каталог `widget/knowledge/` + NgramHashEmbedder,
   детерминированно).
2. **Данные для ответа** — POST /api/v1/chat (LLM — MockTransport):
   системный промпт с RAG-контекстом содержит фрагменты канонического
   ответа — LLM генерирует именно по ним.
"""

import asyncio
import json
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from app.chat.llm import LlmClient
from app.config import Settings
from app.main import create_app
from app.rag.embedder import NgramHashEmbedder
from app.rag.loader import load_knowledge
from app.rag.store import InMemoryKnowledgeStore

KNOWLEDGE_DIR = Path(__file__).resolve().parent.parent / "knowledge"

# (вопрос, ожидаемый title top-1 документа, фрагменты канонического ответа)
CANONICAL_QA = [
    pytest.param(
        "Как заказать мед?",
        "Оформление заказа",
        ("Оплата при получении", "форму"),
        id="how-to-order",
    ),
    pytest.param(
        "Как доставляете заказы?",
        "Доставка и розница",
        ("самовывоз", "СДЭК", "Почта"),
        id="how-delivery",
    ),
    pytest.param(
        "Сколько идет доставка?",
        "Доставка и розница",
        ("2 рабочих дня",),
        id="delivery-time",
    ),
    pytest.param(
        "Почему мед густеет?",
        "Частые вопросы",
        ("кристаллизуется", "естественный процесс"),
        id="crystallization",
    ),
    pytest.param(
        "Сколько стоит доставку?",
        "Доставка и розница",
        ("от 100 рублей",),
        id="delivery-cost",
    ),
    pytest.param(
        "Какой сорт мёда выбрать?",
        "Мёд и цены",
        ("Самый привычный вид", "липовый"),
        id="which-sort",
    ),
    pytest.param(
        "Сколько стоит мед?",
        "Мёд и цены",
        ("от 420 рублей",),
        id="honey-price",
    ),
]


@pytest.fixture(scope="module")
def real_kb() -> InMemoryKnowledgeStore:
    """База знаний над реальным каталогом widget/knowledge/ (без сети)."""
    store = InMemoryKnowledgeStore(NgramHashEmbedder())
    store.index_documents(load_knowledge(KNOWLEDGE_DIR))
    return store


@pytest.fixture()
def faq_chat_client(real_kb):
    """Чат-клиент с LLM на MockTransport; перехватывает запросы к LLM."""
    state: dict = {"requests": []}

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/v1/chat/completions":
            state["requests"].append(request)
            return httpx.Response(
                200,
                json={
                    "id": "chatcmpl-faq",
                    "object": "chat.completion",
                    "model": "test-model",
                    "choices": [
                        {
                            "index": 0,
                            "message": {
                                "role": "assistant",
                                "content": "Тестовый ответ.",
                            },
                            "finish_reason": "stop",
                        }
                    ],
                },
            )
        if request.url.path == "/v1/models":
            return httpx.Response(
                200, json={"data": [{"id": "test-model", "object": "model"}]}
            )
        return httpx.Response(404, json={"error": {"message": "not found"}})

    settings = Settings(
        _env_file=None,
        env="test",
        llm_base_url="http://llm.test/v1",
        llm_model="test-model",
        llm_timeout=10.0,
        rag_top_k=3,
    )
    llm = LlmClient(
        settings, client=httpx.AsyncClient(transport=httpx.MockTransport(handler))
    )
    app = create_app(settings=settings, llm=llm, kb=real_kb)
    try:
        with TestClient(app) as client:
            yield client, state
    finally:
        try:
            asyncio.run(llm.aclose())
        except RuntimeError:
            pass  # луп уже закрыт — мок-транспорт без сокетов, течь безвредна


@pytest.mark.parametrize("question, doc_title, fragments", CANONICAL_QA)
def test_rag_top1_for_common_question(real_kb, question, doc_title, fragments):
    """RAG находит ожидаемый документ top-1 для типового вопроса."""
    del fragments  # уровень RAG проверяет только top-1; фрагменты — во втором тесте
    sources = real_kb.search(question, k=3)
    assert sources, f"источники не найдены для вопроса {question!r}"
    assert sources[0].title == doc_title
    assert sources[0].score > 0


@pytest.mark.parametrize("question, doc_title, fragments", CANONICAL_QA)
def test_chat_context_contains_canonical_answer(
    faq_chat_client, question, doc_title, fragments
):
    """В LLM-контексте есть ожидаемый документ и фрагменты канонического ответа."""
    client, state = faq_chat_client
    response = client.post("/api/v1/chat", json={"message": question})
    assert response.status_code == 200
    captured = state["requests"][-1]
    payload = json.loads(captured.content.decode("utf-8"))
    system = payload["messages"][0]["content"]
    # RAG выбрал ожидаемый документ в качестве источника
    assert doc_title in system
    # Фрагменты канонического ответа попали в контекст LLM
    for fragment in fragments:
        assert fragment in system, f"{fragment!r} нет в LLM-контексте ({question!r})"
