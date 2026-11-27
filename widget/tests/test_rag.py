"""Тесты RAG: чанкинг, индекс (косинус), эмбеддеры."""

import json

import httpx
import pytest

from app.config import Settings
from app.rag.chunking import chunk_text
from app.rag.embedder import (
    EmbeddingUnavailable,
    LlmEmbedder,
    NgramHashEmbedder,
    make_embedder,
)
from app.rag.loader import load_knowledge
from app.rag.store import InMemoryKnowledgeStore


def _dot(left: list[float], right: list[float]) -> float:
    return sum(a * b for a, b in zip(left, right))


def _kb_from(tmp_path, files: dict[str, str]) -> InMemoryKnowledgeStore:
    for name, text in files.items():
        (tmp_path / name).write_text(text, encoding="utf-8")
    store = InMemoryKnowledgeStore(NgramHashEmbedder())
    store.index_documents(load_knowledge(str(tmp_path)))
    return store


# --- чанкинг ---------------------------------------------------------------


def test_chunking_empty_text():
    assert chunk_text("") == []
    assert chunk_text("   \n  ") == []


def test_chunking_short_text_single_chunk():
    assert chunk_text("Короткий текст.") == ["Короткий текст."]


def test_chunking_respects_size_and_covers_text():
    paragraph = "Предложение про мёд из липы. " * 30  # ~750 символов
    chunks = chunk_text(paragraph)
    assert len(chunks) >= 2
    assert all(len(chunk) <= 400 for chunk in chunks)
    joined = " ".join(chunks)
    assert "липы" in joined and "мёд" in joined


def test_chunking_hard_split_with_overlap():
    sentence = "абв" * 500  # 1500 символов без границ — жёсткий рез
    chunks = chunk_text(sentence, size=400, overlap=100)
    assert len(chunks) >= 4
    # соседние чанки пересекаются: хвост предыдущего входит в следующий
    assert chunks[0][-50:] in chunks[1]


def test_chunking_rejects_bad_args():
    with pytest.raises(ValueError):
        chunk_text("текст", size=0)
    with pytest.raises(ValueError):
        chunk_text("текст", size=100, overlap=100)


# --- индекс ----------------------------------------------------------------


def test_search_returns_relevant_document_first(tmp_path):
    store = _kb_from(
        tmp_path,
        {
            "honey.md": "# Мёд\n\nЛиповый мёд стоит 550 рублей за 500 граммов и 990 рублей за килограмм.\n",
            "delivery.md": "# Доставка\n\nДоставка по России от 390 рублей, СДЭК или Почта России.\n",
        },
    )
    assert len(store) == 2
    sources = store.search("Сколько стоит липовый мёд?", k=2)
    assert len(sources) >= 1  # чанки со сходством <= 0 честно исключаются
    assert sources[0].title == "Мёд"
    assert sources[0].score > 0
    assert all(sources[0].score >= s.score for s in sources[1:])


def test_search_respects_k_and_empty(tmp_path):
    store = _kb_from(
        tmp_path,
        {
            "a.md": "# A\n\nТекст про пчёл и мёд.\n",
            "b.md": "# B\n\nДоставка СДЭК по России от 390 рублей.\n",
        },
    )
    assert len(store.search("вопрос", k=1)) == 1
    assert store.search("вопрос", k=0) == []


def test_search_is_deterministic(tmp_path):
    store = _kb_from(
        tmp_path,
        {
            "a.md": "# A\n\nЛиповый мёд, янтарный, аромат липы.\n",
            "b.md": "# B\n\nДоставка СДЭК по России от 390 рублей.\n",
        },
    )
    first = store.search("Сколько стоит доставку?", k=2)
    second = store.search("Сколько стоит доставку?", k=2)
    assert [(s.title, s.score) for s in first] == [(s.title, s.score) for s in second]


# --- эмбеддеры ---------------------------------------------------------------


def test_ngram_embedder_is_deterministic_and_normalized():
    embedder = NgramHashEmbedder()
    first = embedder.embed(["липовый мёд"])[0]
    second = embedder.embed(["липовый мёд"])[0]
    assert first == second
    assert len(first) == 256
    assert abs(sum(v * v for v in first) ** 0.5 - 1.0) < 1e-6


def test_ngram_embedder_ranks_similar_text_higher():
    embedder = NgramHashEmbedder()
    query = embedder.embed(["Сколько стоит доставку?"])[0]
    delivery = embedder.embed(["Доставка по России от 390 рублей"])[0]
    honey = embedder.embed(["Липовый мёд, янтарный, с ароматом цветов"])[0]
    assert _dot(query, delivery) > _dot(query, honey)


def test_llm_embedder_calls_openai_compatible_endpoint():
    seen: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = request.url
        seen["body"] = json.loads(request.content.decode("utf-8"))
        seen["auth"] = request.headers.get("authorization")
        return httpx.Response(
            200,
            json={
                "data": [
                    {"index": 1, "embedding": [0.0, 0.5, 1.0]},
                    {"index": 0, "embedding": [1.0, 0.0, 0.0]},
                ]
            },
        )

    settings = Settings(
        _env_file=None,
        llm_base_url="http://llm.test/v1",
        embedding_model="embed-model",
        llm_api_key="secret",
    )
    embedder = LlmEmbedder(
        settings, client=httpx.Client(transport=httpx.MockTransport(handler))
    )
    vectors = embedder.embed(["первый", "второй"])
    assert str(seen["url"]) == "http://llm.test/v1/embeddings"
    assert seen["body"]["model"] == "embed-model"
    assert seen["body"]["input"] == ["первый", "второй"]
    assert seen["auth"] == "Bearer secret"
    # порядок — по index из ответа, а не по порядку массива
    assert vectors == [[1.0, 0.0, 0.0], [0.0, 0.5, 1.0]]


def test_llm_embedder_raises_on_error_response():
    settings = Settings(_env_file=None, llm_base_url="http://llm.test/v1", embedding_model="m")
    embedder = LlmEmbedder(
        settings,
        client=httpx.Client(
            transport=httpx.MockTransport(
                lambda request: httpx.Response(404, json={"error": "no embeddings"})
            )
        ),
    )
    with pytest.raises(EmbeddingUnavailable):
        embedder.embed(["текст"])


def test_make_embedder_uses_fallback_when_model_not_set():
    settings = Settings(_env_file=None, embedding_model="")
    assert isinstance(make_embedder(settings), NgramHashEmbedder)


def test_make_embedder_falls_back_when_llm_down(monkeypatch):
    settings = Settings(
        _env_file=None, llm_base_url="http://down.test/v1", embedding_model="embed-model"
    )

    class FailingClient:
        def __init__(self, *args, **kwargs):
            pass

        def post(self, *args, **kwargs):
            raise httpx.ConnectError("boom")

        def close(self):
            pass

    monkeypatch.setattr(httpx, "Client", FailingClient)
    assert isinstance(make_embedder(settings), NgramHashEmbedder)
