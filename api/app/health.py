"""Health-эндпоинты для liveness/readiness-проб (Docker, Kubernetes)."""

import logging

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse

from app.deps import get_repository
from app.storage.base import OrderRepository

logger = logging.getLogger(__name__)

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict[str, str]:
    """Liveness: процесс жив (без проверки внешних зависимостей)."""
    return {"status": "ok"}


@router.get("/health/ready")
def ready(repository: OrderRepository = Depends(get_repository)) -> JSONResponse:
    """Readiness: приложение готово принимать заявки (БД доступна)."""
    try:
        repository.ping()
    except Exception as exc:  # noqa: BLE001 — проб не должна падать трейсом
        logger.warning("Readiness check failed: %s", exc)
        return JSONResponse(
            status_code=503,
            content={"status": "unavailable", "reason": "database"},
        )
    return JSONResponse(status_code=200, content={"status": "ready"})
