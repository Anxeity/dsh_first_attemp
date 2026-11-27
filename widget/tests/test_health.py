"""Тесты health-проб и OpenAPI-совместимости."""

import httpx


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ready_when_llm_up(client):
    response = client.get("/health/ready")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["llm"] is True
    assert body["docs_indexed"] == 3  # три .md в knowledge_dir фикстуры


def test_ready_503_when_llm_down(make_app):
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused")

    with make_app(handler) as client:
        response = client.get("/health/ready")
    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "degraded"
    assert body["llm"] is False
    assert body["docs_indexed"] == 3


def test_openapi_schema(client):
    """OpenAPI 3.1: контракт POST /api/v1/chat с response-models."""
    response = client.get("/openapi.json")
    assert response.status_code == 200
    schema = response.json()
    assert schema["openapi"].startswith("3.1")
    assert schema["info"]["title"]
    paths = schema["paths"]
    assert "/api/v1/chat" in paths
    post = paths["/api/v1/chat"]["post"]
    assert post["responses"]["200"]["content"]["application/json"]["schema"] == {
        "$ref": "#/components/schemas/ChatReply"
    }
    schemas = schema["components"]["schemas"]
    assert "ChatRequest" in schemas
    assert "ChatReply" in schemas
    assert "ChatHistoryMessage" in schemas
    assert "ChatSource" in schemas


def test_swagger_docs_available(client):
    response = client.get("/docs")
    assert response.status_code == 200
