"""Тесты эндпоинта приёма заявок и health-проб."""

VALID_ORDER = {
    "name": "Иван Петров",
    "phone": "+7 900 123-45-67",
    "honey": "Липовый",
    "comment": "Доставка до двери",
}


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ready(client):
    response = client.get("/health/ready")
    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


def test_create_order_ok(client):
    response = client.post("/api/v1/orders", json=VALID_ORDER)
    assert response.status_code == 201
    body = response.json()
    assert set(body) == {"id", "created_at"}
    assert len(body["id"]) == 36  # UUID


def test_orders_are_persisted_and_unique(client):
    first = client.post("/api/v1/orders", json=VALID_ORDER)
    second = client.post("/api/v1/orders", json=VALID_ORDER)
    assert first.status_code == 201
    assert second.status_code == 201
    assert second.json()["id"] != first.json()["id"]


def test_phone_is_normalized_for_various_formats(client):
    for raw in ("79001234567", "8 900 123-45-67", "+79001234567", "+7 900 123 45 67"):
        response = client.post("/api/v1/orders", json={**VALID_ORDER, "phone": raw})
        assert response.status_code == 201, raw


def test_invalid_phone(client):
    for bad in ("123", "812345", "телефон", "1" * 12):
        response = client.post("/api/v1/orders", json={**VALID_ORDER, "phone": bad})
        assert response.status_code == 422, bad


def test_invalid_name(client):
    response = client.post("/api/v1/orders", json={**VALID_ORDER, "name": "И"})
    assert response.status_code == 422


def test_comment_too_long(client):
    response = client.post(
        "/api/v1/orders", json={**VALID_ORDER, "comment": "х" * 501}
    )
    assert response.status_code == 422


def test_missing_required_fields(client):
    response = client.post("/api/v1/orders", json={"name": "Иван"})
    assert response.status_code == 422
