"""Тестовое окружение модуля консультации.

Без инфраструктуры: LLM и эмбеддинги — httpx.MockTransport (DI в
create_app), база знаний — временный каталог с .md-файлами.
"""

import asyncio

import httpx
import pytest
from fastapi.testclient import TestClient

from app.chat.llm import LlmClient
from app.config import Settings
from app.main import create_app
from app.rag.embedder import NgramHashEmbedder
from app.rag.loader import load_knowledge
from app.rag.store import InMemoryKnowledgeStore


def default_llm_handler(request: httpx.Request) -> httpx.Response:
    """Отвечает как локальная LLM: /chat/completions и /models."""
    path = request.url.path
    if path == "/v1/chat/completions":
        return httpx.Response(
            200,
            json={
                "id": "chatcmpl-test",
                "object": "chat.completion",
                "model": "test-model",
                "choices": [
                    {
                        "index": 0,
                        "message": {
                            "role": "assistant",
                            "content": (
                                "Наш хит — липовый: 550 ₽ за 500 г, 990 ₽ за килограмм. "
                                "Ароматный, мягкий — отлично подходит к чаю."
                            ),
                        },
                        "finish_reason": "stop",
                    }
                ],
            },
        )
    if path == "/v1/models":
        return httpx.Response(200, json={"data": [{"id": "test-model", "object": "model"}]})
    return httpx.Response(404, json={"error": {"message": "not found"}})


@pytest.fixture()
def settings() -> Settings:
    return Settings(
        _env_file=None,  # не читать .env из рабочей директории
        env="test",
        llm_base_url="http://llm.test/v1",
        llm_model="test-model",
        llm_timeout=10.0,
        rag_top_k=3,
    )


@pytest.fixture()
def llm_client_transport() -> dict:
    """Состояние мок-транспорта: тесты могут менять handler на лету."""
    return {"handler": default_llm_handler}


@pytest.fixture()
def knowledge_dir(tmp_path) -> str:
    (tmp_path / "honey.md").write_text(
        "# Мёд и цены\n\n"
        "Липовый мёд: 550 рублей за 500 граммов, 990 рублей за килограмм. "
        "Ароматный, янтарный, мягкий.\n\n"
        "Акациевый мёд: 590 рублей за 500 граммов. Лёгкий, светлый, почти прозрачный.\n",
        encoding="utf-8",
    )
    (tmp_path / "delivery.md").write_text(
        "# Доставка\n\n"
        "По Краснодару бесплатно при заказе от 2000 рублей. "
        "По России — от 390 рублей, СДЭК или Почта России.\n",
        encoding="utf-8",
    )
    (tmp_path / "contacts.md").write_text(
        "# Контакты\n\n"
        "Телефон +7 900 000-00-00, WhatsApp. Работаем ежедневно с 9:00 до 19:00. "
        "Адрес: Краснодарский край, ст. Свободная.\n",
        encoding="utf-8",
    )
    return str(tmp_path)


@pytest.fixture()
def kb(knowledge_dir) -> InMemoryKnowledgeStore:
    """База знаний на локальном fallback-эмбеддере (без сети)."""
    store = InMemoryKnowledgeStore(NgramHashEmbedder())
    store.index_documents(load_knowledge(knowledge_dir))
    return store


@pytest.fixture()
def llm(settings, llm_client_transport) -> LlmClient:
    def handler(request: httpx.Request) -> httpx.Response:
        return llm_client_transport["handler"](request)

    client = LlmClient(settings, client=httpx.AsyncClient(transport=httpx.MockTransport(handler)))
    yield client
    try:
        asyncio.run(client.aclose())
    except RuntimeError:
        pass  # луп уже закрыт — мок-транспорт без сокетов, течь безвредна


@pytest.fixture()
def client(settings, llm, kb) -> TestClient:
    app = create_app(settings=settings, llm=llm, kb=kb)
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def make_app(settings, kb):
    """Фабрика приложения с произвольным LLM-хэндлером (для сценариев 502/503)."""

    def _make(handler) -> TestClient:
        llm = LlmClient(
            settings, client=httpx.AsyncClient(transport=httpx.MockTransport(handler))
        )
        return TestClient(create_app(settings=settings, llm=llm, kb=kb))

    return _make
