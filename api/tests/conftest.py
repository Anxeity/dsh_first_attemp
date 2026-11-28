"""Тестовое окружение: SQLite in-memory вместо PostgreSQL.

Инфраструктура (docker/БД) не нужна: репозитории подставляются
в фабрику create_app через DI.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool

from app.main import create_app
from app.models import Base
from app.storage.base import HoneyRecord
from app.storage.sqlalchemy import SqlAlchemyHoneyRepository, SqlAlchemyOrderRepository

# Сид таблицы honeys — те же данные, что в web/src/lib/content.ts
# (в продакшене сидит миграция 0002_create_honeys).
TEST_HONEYS = [
    HoneyRecord(
        id="linden",
        name="Липовый",
        origin="с липовых бров, май",
        description="Янтарный, с ароматом липового цвета и мягким послевкусием. Тот самый мёд, который пьют с чаем с детства.",
        price_500=550,
        price_1000=990,
        color="#f5b301",
        badge="Хит",
    ),
    HoneyRecord(
        id="acacia",
        name="Акациевый",
        origin="с белой акации, апрель",
        description="Лёгкий, светлый, почти прозрачный. Медленно кристаллизуется — долго остаётся жидким и нежным.",
        price_500=590,
        price_1000=1050,
        color="#ffd97d",
        badge=None,
    ),
    HoneyRecord(
        id="buckwheat",
        name="Гречишный",
        origin="с гречишных полей, август",
        description="Тёмный, насыщенный, с карамельной горчинкой. Богат минералами — для тех, кто любит характер.",
        price_500=490,
        price_1000=870,
        color="#8a5a2b",
        badge=None,
    ),
    HoneyRecord(
        id="pine",
        name="Сосновый",
        origin="с соснового бора, июль",
        description="Сборный бор: сосна, мох, хвоя. Тёплый, густой, с лёгкой смолистой нотой в аромате.",
        price_500=420,
        price_1000=740,
        color="#c98a2b",
        badge=None,
    ),
]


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
    honey_repository = SqlAlchemyHoneyRepository(engine)
    honey_repository.upsert(TEST_HONEYS)
    app = create_app(
        repository=SqlAlchemyOrderRepository(engine),
        honey_repository=honey_repository,
    )
    with TestClient(app) as test_client:
        yield test_client
