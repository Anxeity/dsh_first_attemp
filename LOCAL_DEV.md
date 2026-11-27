# Инструкция по локальному запуску

Проект «Медовая слобода»: лендинг (Next.js, `web/`) + API приёма заявок
(FastAPI, `api/`) + PostgreSQL.

## Способ 1: Docker Compose (рекомендуется)

Один запуск — веб, API и база данных:

```bash
docker compose up --build
```

| Сервис   | Адрес | Что там |
|----------|-------|---------|
| `web`    | http://localhost:3000 | лендинг; форма заявок отправляется на `POST /api/v1/orders` |
| `api`    | http://localhost:8000 | FastAPI: `/health`, `/health/ready`, `/api/v1/orders`, Swagger — http://localhost:8000/docs |
| `postgres` | localhost:5432 | БД `medovaya`, юзер `medovaya`/`medovaya` (для отладки psql) |

Первый старт: собираются оба образа и поднимается PostgreSQL. Миграции
(`alembic upgrade head`) применяются автоматически при старте контейнера `api`
(см. `api/docker-entrypoint.sh`).

Остановка:

```bash
docker compose down          # контейнеры и сеть (данные БД остаются в volume pgdata)
docker compose down -v       # + удаление данных БД
```

Проверка работы (E2E):

```bash
curl -X POST http://localhost:3000/api/v1/orders \
  -H 'Content-Type: application/json' \
  -d '{"name":"Тест","phone":"+7 900 123-45-67","honey":"Липовый"}'
# → 201 {"id": "...", "created_at": "..."}

docker compose exec postgres psql -U medovaya -d medovaya -c 'SELECT * FROM orders;'
```

Переопределение портов/паролей — через `.env` в корне (шаблон `compose.env.example`):
`WEB_PORT`, `API_PORT`, `PG_PORT`, `POSTGRES_PASSWORD`, `CORS_ORIGINS`.

## Способ 2: локальная разработка без Docker (hot reload)

Нужны: Node.js ≥ 20, Python 3.12, запущенный PostgreSQL
(например, `docker compose up -d postgres`).

```bash
# терминал 1 — API (uvicorn с autoreload)
cd api
python -m venv .venv && .venv\Scripts\activate        # Windows (Linux/macOS: source .venv/bin/activate)
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
# → http://localhost:8000, Swagger: http://localhost:8000/docs

# терминал 2 — фронт
cd web
npm install
npm run dev
# → http://localhost:3000
```

Запросы `POST /api/v1/orders` с лендинга в этом режиме идут через route
handler `web/src/app/api/[...path]/route.ts`, который проксирует их на
`API_PROXY_TARGET` (по умолчанию `http://localhost:8000`) — CORS не нужен.

### Тесты API

```bash
cd api
pytest            # 9 тестов: 201/валидация 422/нормализация телефона/health (SQLite in-memory)
```

### Команды фронта

| Команда | Назначение |
|---|---|
| `npm run dev` | Dev-сервер с hot reload → http://localhost:3000 |
| `npm run build` | Продакшен-сборка (SSG + `output: standalone`) |
| `npm run start` | Запуск продакшен-сборки (сначала `npm run build`) |
| `npm run lint` | ESLint (`next/core-web-vitals` + `next/typescript`) |

## Структура проекта

```
├── compose.yaml        — docker compose: web + api + postgres
├── compose.env.example — шаблон .env для compose (порты, пароли)
├── web/                — фронтенд (Next.js 16, App Router, Tailwind 4)
│   ├── src/
│   │   ├── app/
│   │   │   ├── api/[...path]/route.ts — прокси /api/* → API_PROXY_TARGET
│   │   │   ├── layout.tsx              — метаданные, шрифты
│   │   │   ├── page.tsx                — секции + JSON-LD
│   │   │   └── globals.css             — дизайн-токены
│   │   ├── components/                 — секции лендинга (Header … Footer)
│   │   └── lib/
│   │       ├── site.ts                 — контакты (плейсхолдеры)
│   │       ├── content.ts              — мёд, цены, отзывы, FAQ
│   │       └── api.ts                  — клиент API (submitOrder)
│   └── Dockerfile                      — multi-stage, output: standalone
├── api/                — бэкенд (FastAPI, SQLAlchemy 2.0, Alembic)
│   ├── app/
│   │   ├── main.py       — create_app() (DI репозитория)
│   │   ├── api/v1/orders.py — POST /api/v1/orders
│   │   ├── models/       — ORM (orders)
│   │   ├── schemas/      — pydantic (валидация + нормализация телефона)
│   │   ├── storage/      — OrderRepository (Protocol) + SQLAlchemy-реализация
│   │   ├── health.py     — /health, /health/ready
│   │   └── config.py     — pydantic-settings (ENV, DATABASE_URL, …)
│   ├── alembic/          — миграции (0001_create_orders)
│   ├── tests/            — pytest + TestClient (SQLite in-memory)
│   └── Dockerfile        — python:3.12-slim, non-root, alembic upgrade head
└── deploy/k8s/           — манифесты Kubernetes (namespace, web, api, HPA, ingress)
```

## Архитектура приёмки заявок

Браузер → `POST /api/v1/orders` (web) → route handler (Next.js) →
`API_PROXY_TARGET` → FastAPI (валидация pydantic, нормализация телефона) →
SQLAlchemy → PostgreSQL (таблица `orders`, UUID PK).

- **Один origin**: в браузере API «живёт» под тем же доменом, что и сайт
  (proxy/ingress), CORS-головки нужны только для прямого кросс-оригинного
  доступа (CORS_ORIGINS).
- **Телефон** нормализуется в `+7XXXXXXXXXX` (принимает `7…`, `8…`, `+7…`).
- **Миграции**: `alembic upgrade head` — в Docker entrypoint; в Kubernetes —
  один раз вручную до скейла (HPA).

## Кастомизация (фронт)

- **Контакты** — `web/src/lib/site.ts`.
- **Контент** (сорта, цены, отзывы, FAQ) — `web/src/lib/content.ts`.
- **Цвета** — `@theme` в `web/src/app/globals.css`; **шрифты** — `web/src/app/layout.tsx`.
- **Реальные фото** — SVG-иллюстрации в `web/src/components/illustrations.tsx`;
  замените на `next/image` + `public/`.

## Деплой

- **Docker (единый хост)**: `docker compose up -d --build` за ингрессом/reverse-proxy.
- **Kubernetes**: манифесты в `deploy/k8s/` (namespace `medovaya`):
  web (Deployment ×2) и api (Deployment + Service + **HPA 1–5**) за Ingress
  (`/api` → api, `/` → web). `DATABASE_URL` — в Secret (`api-secret.example.yaml`),
  образы и домен — подставить свои (`registry.example.com/medovaya/*`, `shop.example.com`).
- **Vercel/статик**: фронт статичен (SSG), но приём заявок нужен API —
  Vercel только как опция для витрины; заявки идут через `API_PROXY_TARGET`.
