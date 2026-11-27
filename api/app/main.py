"""Фабрика приложения.

create_app(repository) позволяет тестам подставить любую реализацию
репозитория (например, SQLite) без PostgreSQL.
"""

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine

from app import config as app_config
from app.api.v1.orders import router as orders_router
from app.health import router as health_router
from app.storage.base import OrderRepository
from app.storage.sqlalchemy import SqlAlchemyOrderRepository


def create_app(repository: OrderRepository | None = None) -> FastAPI:
    settings = app_config.get_settings()

    if repository is None:
        engine = create_engine(settings.database_url, pool_pre_ping=True)
        repository = SqlAlchemyOrderRepository(engine)

    app = FastAPI(
        title="Медовая слобода API",
        version="1.0.0",
        description="Приём заявок на мёд (лендинг → API → PostgreSQL).",
    )
    app.state.repository = repository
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

    logging.basicConfig(level=settings.log_level.upper())
    return app


app = create_app()
