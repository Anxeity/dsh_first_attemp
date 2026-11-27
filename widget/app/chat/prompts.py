"""Промпты консультанта: системная инструкция и сборка сообщений."""

from app.chat.schemas import ChatRequest, ChatSource


def build_system_prompt(sources: list[ChatSource]) -> str:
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
    return (
        "Ты — консультант онлайн-магазина пасеки «Медовая слобода» "
        "(собственная пасека в Краснодарском крае, розничный магазин "
        "и доставка по России).\n\n"
        "Правила:\n"
        "1. Отвечай только на основе данных ниже и контекста разговора; "
        "не выдумывай цены, сроки и обещания.\n"
        "2. Если данных не хватает — честно скажи, что нужно уточнить у "
        "человека, и предложи позвонить или написать.\n"
        "3. Кратко: 2–6 предложений, тёплый тон, по-русски.\n"
        "4. Цены и условия называй ровно так, как в данных.\n"
        "5. Вопросы о лечении и дозировках — перенаправляй к врачу.\n\n"
        f"Данные:\n{data}"
    )


def build_messages(sources: list[ChatSource], request: ChatRequest) -> list[dict[str, str]]:
    """system + история + текущий вопрос (формат OpenAI chat)."""
    messages: list[dict[str, str]] = [
        {"role": "system", "content": build_system_prompt(sources)}
    ]
    for item in request.history:
        messages.append({"role": item.role, "content": item.content})
    messages.append({"role": "user", "content": request.message})
    return messages
