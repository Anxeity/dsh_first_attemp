"""Промпты консультанта: системная инструкция и сборка сообщений."""

from __future__ import annotations

from typing import Any

from app.chat.schemas import ChatRequest, ChatSource

ORDER_RULES = (
    "6. Заказы: если клиент хочет заказать мёд (включая сообщение «Хочу "
    "заказать мёд» от кнопки «Создать заказ»), соберите в диалоге: имя, "
    "телефон (формат +7) и сорт мёда. Сорта и цены — только из инструмента "
    "list_honeys (вызвать, если клиент спрашивает цены или выбирает сорт). "
    "Когда все данные собраны — создайте заказ инструментом create_order. "
    "После успешного возврата инструмента подтвердите заказ номером (id) и "
    "сообщите, что оплата — при получении. Если create_order вернул ошибку "
    "(например, неверный телефон) — попросите клиента уточнить данные и "
    "повторите. Если MCP-сервер недоступен — предложите оформить заказ "
    "через форму на сайте (кнопка «Заказать мёд») или позвонить.\n"
)


def build_system_prompt(sources: list[ChatSource], tools_enabled: bool = False) -> str:
    """Системная инструкция с выбранными RAG-источниками."""
    if sources:
        data = "\n\n".join(
            f"[{index}] {source.title}\n{source.excerpt}"
            for index, source in enumerate(sources, start=1)
        )
    else:
        data = (
            "Подходящих данных в базе знаний не найдено — честно скажи, "
            "что вопрос выходит за пределы наших данных, и предложи позвонить "
            "человеку (телефон — в базе знаний, документ «Контакты»)."
        )
    rules = (
        "Правила:\n"
        "1. Отвечай только на основе данных ниже и контекста разговора; "
        "не выдумывай цены, сроки и обещания.\n"
        "2. Если данных не хватает — честно скажи, что нужно уточнить у "
        "человека, и предложи позвонить или написать.\n"
        "3. Кратко: 2–6 предложений, тёплый тон, по-русски.\n"
        "4. Цены и условия называй ровно так, как в данных.\n"
        "5. Вопросы о лечении и дозировках — перенаправляй к врачу.\n"
    )
    if tools_enabled:
        rules += ORDER_RULES
    return (
        "Ты — консультант онлайн-магазина пасеки «Медовая слобода» "
        "(собственная пасека в Краснодарском крае, розничный магазин "
        "и доставка по России).\n\n"
        f"{rules}\n"
        f"Данные:\n{data}"
    )


def build_messages(
    sources: list[ChatSource],
    request: ChatRequest,
    tools_enabled: bool = False,
) -> list[dict[str, Any]]:
    """system + история + текущий вопрос (формат OpenAI chat)."""
    messages: list[dict[str, Any]] = [
        {
            "role": "system",
            "content": build_system_prompt(sources, tools_enabled=tools_enabled),
        }
    ]
    for item in request.history:
        messages.append({"role": item.role, "content": item.content})
    messages.append({"role": "user", "content": request.message})
    return messages
