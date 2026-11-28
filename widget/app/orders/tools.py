"""Инструменты LLM (OpenAI function-calling) → MCP-инструменты mcp/.

Имена совпадают один-в-один с инструментами MCP-сервера
(create_order, list_honeys): tool_call LLM напрямую исполняется
McpOrderClient.call_tool.
"""

# Инструменты, которые LLM имеет право вызывать (всё остальное — ошибка).
MCP_TOOL_NAMES = {"create_order", "list_honeys"}

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "list_honeys",
            "description": (
                "Список сортов мёда с ценами: id, название, происхождение, "
                "цена за 500 г и за 1000 г. Вызвать, если клиент спрашивает "
                "цены/сорта или выбирает сорт перед заказом — чтобы не "
                "выдумывать данные."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_order",
            "description": (
                "Создать заказ на мёд: имя клиента, телефон (+7), сорт "
                "(название или «несколько сортов»), комментарий (необязательно). "
                "Вызвать только после того, как все данные собраны у клиента. "
                "Возвращает номер заявки (id) и время создания."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Имя клиента"},
                    "phone": {
                        "type": "string",
                        "description": "Телефон в формате +7 (например, +7 900 123-45-67)",
                    },
                    "honey": {
                        "type": "string",
                        "description": (
                            "Название сорта (например, «Липовый») или "
                            "«несколько сортов»"
                        ),
                    },
                    "comment": {"type": "string", "description": "Комментарий к заказу (необязательно)"},
                },
                "required": ["name", "phone", "honey"],
                "additionalProperties": False,
            },
        },
    },
]
