"""Тестовое окружение: SQLite in-memory вместо PostgreSQL.

Инфраструктура (docker/БД) не нужна: репозиторий подставляется
в фабрику create_app через DI.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool

from app.main import create_app
from app.models import Base
from app.storage.sqlalchemy import SqlAlchemyOrderRepository


@pytest.fixture()
def client():
    # StaticPool: единое соединение — иначе in-memory БД невидима
    # между разными подключениями.
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    repository = SqlAlchemyOrderRepository(engine)
    app = create_app(repository=repository)
    with TestClient(app) as test_client:
        yield test_client
