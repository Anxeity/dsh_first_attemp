"""DI-зависимости API-слоя (паттерн api/app/deps.py)."""

from fastapi import Request

from app.chat.service import ChatService


def get_chat_service(request: Request) -> ChatService:
    """Чат-сервис из app.state (подставляется в create_app)."""
    return request.app.state.chat_service
