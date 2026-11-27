# Медовая слобода

Лендинг фермы мёда + бэкенд приёма заявок + модуль консультации клиентов.

- **`web/`** — фронтенд: Next.js 16 (App Router, Turbopack, Tailwind CSS 4).
  Статичный лендинг (SSG); форма заявок шлёт `POST /api/v1/orders`,
  виджет консультации — `POST /widget/api/v1/chat` (route handler-прокси).
- **`api/`** — бэкенд: FastAPI + SQLAlchemy 2.0 + Alembic + PostgreSQL.
  Приём и валидация заявок (нормализация телефона), health-пробы.
- **`widget/`** — модуль консультации (отдельный бэкенд): FastAPI,
  собственный RAG (база знаний `knowledge/*.md`) и подключение к
  локальной LLM через OpenAI-совместимый протокол
  (`LLM_BASE_URL`/`LLM_MODEL` — в `.env`), OpenAPI/Swagger, health-пробы.
- **`compose.yaml`** — единый локальный запуск: `docker compose up --build`
  → web :3000, api :8000, widget :8100, postgres :5432.
- **`deploy/k8s/`** — манифесты Kubernetes (namespace, web, api, HPA 1–5,
  widget, ingress `/api`→api, `/widget`→widget).

Подробности — в [LOCAL_DEV.md](LOCAL_DEV.md), план этапа 2 — в
[plan/PLAN-BACKEND.md](plan/PLAN-BACKEND.md), контекст для AI-агентов —
в [CONTEXT.md](CONTEXT.md).
