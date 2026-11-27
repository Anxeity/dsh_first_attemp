# Медовая слобода

Лендинг фермы мёда + бэкенд приёма заявок.

- **`web/`** — фронтенд: Next.js 16 (App Router, Turbopack, Tailwind CSS 4).
  Статичный лендинг (SSG); форма заявок шлёт `POST /api/v1/orders`
  через route handler-прокси на `API_PROXY_TARGET`.
- **`api/`** — бэкенд: FastAPI + SQLAlchemy 2.0 + Alembic + PostgreSQL.
  Приём и валидация заявок (нормализация телефона), health-пробы.
- **`compose.yaml`** — единый локальный запуск: `docker compose up --build`
  → web :3000, api :8000, postgres :5432.
- **`deploy/k8s/`** — манифесты Kubernetes (namespace, web, api, HPA 1–5, ingress).

Подробности — в [LOCAL_DEV.md](LOCAL_DEV.md), план этапа 2 — в
[plan/PLAN-BACKEND.md](plan/PLAN-BACKEND.md), контекст для AI-агентов —
в [CONTEXT.md](CONTEXT.md).
