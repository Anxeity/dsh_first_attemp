"""Тесты POST /api/v1/chat: 200 + sources, 422, 502/503."""

import json

import httpx


def test_chat_200_reply_with_sources(client):
    response = client.post("/api/v1/chat", json={"message": "Сколько стоит липовый мёд?"})
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"reply", "sources", "model"}
    assert body["model"] == "test-model"
    assert body["reply"]
    assert body["sources"], "в ответе должны быть источники RAG"
    source = body["sources"][0]
    assert set(source) == {"title", "excerpt", "score"}
    assert source["score"] > 0
    # вопрос про цены → среди источников документ про мёд
    assert any("Мёд" in s["title"] for s in body["sources"])


def test_chat_sends_system_prompt_with_context(client, llm_client_transport):
    captured: list[httpx.Request] = []
    original = llm_client_transport["handler"]

    def handler(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        return original(request)

    llm_client_transport["handler"] = handler
    response = client.post(
        "/api/v1/chat",
        json={
            "message": "А доставка по России сколько стоит?",
            "history": [
                {"role": "user", "content": "Привет!"},
                {"role": "assistant", "content": "Здравствуйте! Помогу с выбором мёда."},
            ],
        },
    )
    assert response.status_code == 200
    request = captured[-1]
    assert str(request.url) == "http://llm.test/v1/chat/completions"
    payload = json.loads(request.content.decode("utf-8"))
    assert payload["model"] == "test-model"
    messages = payload["messages"]
    # системный промпт с RAG-контекстом (вырезка из delivery.md)
    assert messages[0]["role"] == "system"
    assert "Данные" in messages[0]["content"]
    assert "от 390" in messages[0]["content"]
    # история и текущий вопрос сохранены
    assert {"role": "user", "content": "Привет!"} in messages
    assert messages[-1] == {"role": "user", "content": "А доставка по России сколько стоит?"}


def test_chat_422_on_blank_message(client):
    for bad in ("", "   ", None):
        payload = {"message": bad} if bad is not None else {}
        response = client.post("/api/v1/chat", json=payload)
        assert response.status_code == 422, bad


def test_chat_422_on_long_message(client):
    response = client.post("/api/v1/chat", json={"message": "мёд" * 251})
    assert response.status_code == 422


def test_chat_422_on_bad_history_role(client):
    response = client.post(
        "/api/v1/chat",
        json={"message": "Привет", "history": [{"role": "system", "content": "hi"}]},
    )
    assert response.status_code == 422


def test_chat_422_on_long_history_content(client):
    response = client.post(
        "/api/v1/chat",
        json={"message": "Привет", "history": [{"role": "user", "content": "мёд" * 700}]},
    )
    assert response.status_code == 422


def test_chat_422_on_too_much_history(client):
    history = [{"role": "user", "content": f"сообщение {i}"} for i in range(13)]
    response = client.post("/api/v1/chat", json={"message": "Привет", "history": history})
    assert response.status_code == 422


def test_chat_503_when_llm_unreachable(make_app):
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused")

    with make_app(handler) as client:
        response = client.post("/api/v1/chat", json={"message": "Привет"})
    assert response.status_code == 503
    assert "недоступен" in response.json()["detail"]


def test_chat_503_when_llm_server_error(make_app):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, json={"error": "internal"})

    with make_app(handler) as client:
        response = client.post("/api/v1/chat", json={"message": "Привет"})
    assert response.status_code == 503


def test_chat_502_when_llm_rejects(make_app):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(400, json={"error": {"message": "model not found"}})

    with make_app(handler) as client:
        response = client.post("/api/v1/chat", json={"message": "Привет"})
    assert response.status_code == 502
    assert "400" in response.json()["detail"]


def test_chat_502_on_empty_completion(make_app):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "id": "x",
                "object": "chat.completion",
                "model": "test-model",
                "choices": [
                    {"index": 0, "message": {"role": "assistant", "content": "   "}, "finish_reason": "stop"}
                ],
            },
        )

    with make_app(handler) as client:
        response = client.post("/api/v1/chat", json={"message": "Привет"})
    assert response.status_code == 502
