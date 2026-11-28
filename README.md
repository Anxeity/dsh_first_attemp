# Медовая слобода

Лендинг фермы мёда + бэкенд приёма заявок + модуль консультации клиентов.

- **`web/`** — фронтенд: Next.js 16 (App Router, Turbopack, Tailwind CSS 4).
  Статичный лендинг (SSG); форма заявок шлёт `POST /api/v1/orders` (сорта —
  из `GET /api/v1/honeys`), виджет консультации — `POST /widget/api/v1/chat`
  (route handler-прокси); кнопка «Создать заказ» в виджете — заказ через чат.
- **`api/`** — бэкенд: FastAPI + SQLAlchemy 2.0 + Alembic + PostgreSQL.
  Приём и валидация заявок (нормализация телефона), каталог сортов с ценами
  (`GET /api/v1/honeys`, таблица `honeys`), health-пробы.
- **`widget/`** — модуль консультации (отдельный бэкенд): FastAPI,
  собственный RAG (база знаний `knowledge/*.md`) и подключение к
  локальной LLM через OpenAI-совместимый протокол
  (`LLM_BASE_URL`/`LLM_MODEL` — в `.env`), OpenAPI/Swagger, health-пробы.
  Заказы из чата — через LLM tool calling и MCP-клиент (модуль `mcp/`).
- **`mcp/`** — MCP-адаптер заказов (отдельный модуль): FastMCP,
  streamable HTTP на `:8200/mcp`; инструменты `create_order`,
  `list_honeys` → REST `api/`; без БД и бизнес-логики.
- **`compose.yaml`** — единый локальный запуск: `docker compose up --build`
  → web :3000, api :8000, widget :8100, mcp :8200, postgres :5432.
- **`deploy/k8s/`** — манифесты Kubernetes (namespace, web, api, HPA 1–5,
  widget, mcp, ingress `/api`→api, `/widget`→widget).

Подробности — в [LOCAL_DEV.md](LOCAL_DEV.md), план этапа 2 — в
[plan/PLAN-BACKEND.md](plan/PLAN-BACKEND.md), контекст для AI-агентов —
в [CONTEXT.md](CONTEXT.md).
