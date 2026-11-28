"""Тесты GET /api/v1/honeys (таблица honeys, сид — данные content.ts)."""

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool

from app.main import create_app
from app.models import Base
from app.storage.sqlalchemy import SqlAlchemyHoneyRepository, SqlAlchemyOrderRepository


def test_list_honeys_ok(client):
    response = client.get("/api/v1/honeys")
    assert response.status_code == 200
    body = response.json()
    assert len(body) == 4
    for item in body:
        assert set(item) == {
            "id",
            "name",
            "origin",
            "description",
            "price500",
            "price1000",
            "color",
            "badge",
        }


def test_list_honeys_sorted_by_price_ascending(client):
    body = client.get("/api/v1/honeys").json()
    prices = [item["price500"] for item in body]
    assert prices == sorted(prices)
    # Канон «цены начинаются от 420 рублей» — первым идёт самый дешёвый.
    assert body[0]["id"] == "pine"
    assert body[0]["price500"] == 420


def test_list_honeys_prices_match_content(client):
    body = client.get("/api/v1/honeys").json()
    by_id = {item["id"]: item for item in body}
    assert by_id["linden"]["price500"] == 550
    assert by_id["linden"]["price1000"] == 990
    assert by_id["linden"]["badge"] == "Хит"
    assert by_id["acacia"]["price500"] == 590
    assert by_id["acacia"]["price1000"] == 1050
    assert by_id["acacia"]["badge"] is None
    assert by_id["buckwheat"]["price500"] == 490
    assert by_id["pine"]["price1000"] == 740


def test_list_honeys_empty_catalog():
    """Отдельное приложение с пустой таблицей — 200 и пустой список."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    app = create_app(
        repository=SqlAlchemyOrderRepository(engine),
        honey_repository=SqlAlchemyHoneyRepository(engine),
    )
    with TestClient(app) as test_client:
        response = test_client.get("/api/v1/honeys")
    assert response.status_code == 200
    assert response.json() == []