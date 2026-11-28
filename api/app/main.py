"""Фабрика приложения.

create_app(repository, honey_repository) позволяет тестам подставить
любые реализации репозиториев (например, SQLite) без PostgreSQL.
"""

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import Engine, create_engine

from app import config as app_config
from app.api.v1.honeys import router as honeys_router
from app.api.v1.orders import router as orders_router
from app.health import router as health_router
from app.storage.base import HoneyRepository, OrderRepository
from app.storage.sqlalchemy import SqlAlchemyHoneyRepository, SqlAlchemyOrderRepository


def create_app(
    repository: OrderRepository | None = None,
    honey_repository: HoneyRepository | None = None,
) -> FastAPI:
    settings = app_config.get_settings()

    engine: Engine | None = None
    if repository is None:
        engine = create_engine(settings.database_url, pool_pre_ping=True)
        repository = SqlAlchemyOrderRepository(engine)
    if honey_repository is None:
        if engine is None:
            # Передан только repository (тесты) — второй engine.
            engine = create_engine(settings.database_url, pool_pre_ping=True)
        honey_repository = SqlAlchemyHoneyRepository(engine)

    app = FastAPI(
        title="Медовая слобода API",
        version="1.0.0",
        description=(
            "Приём заявок на мёд и каталог сортов с ценами "
            "(лендинг → API → PostgreSQL)."
        ),
    )
    app.state.repository = repository
    app.state.honey_repository = honey_repository
    app.state.settings = settings

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health_router)
    app.include_router(orders_router, prefix="/api/v1")
    app.include_router(honeys_router, prefix="/api/v1")

    logging.basicConfig(level=settings.log_level.upper())
    return app


app = create_app()
