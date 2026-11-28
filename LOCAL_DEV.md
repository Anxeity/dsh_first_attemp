# Инструкция по локальному запуску

Проект «Медовая слобода»: лендинг (Next.js, `web/`) + API приёма заявок
(FastAPI, `api/`) + модуль консультации клиентов (FastAPI + RAG + LLM,
`widget/`) + PostgreSQL.

## Способ 1: Docker Compose (рекомендуется)

Один запуск — веб, API и база данных:

```bash
docker compose up --build
```

| Сервис   | Адрес | Что там |
|----------|-------|---------|
| `web`    | http://localhost:3000 | лендинг; форма заявок отправляется на `POST /api/v1/orders` |
| `api`    | http://localhost:8000 | FastAPI: `/health`, `/health/ready`, `/api/v1/orders`, Swagger — http://localhost:8000/docs |
| `widget` | http://localhost:8100 | Консультант: `/health`, `/health/ready`, `/api/v1/chat`, OpenAPI — http://localhost:8100/docs |
| `postgres` | localhost:5432 | БД `medovaya`, юзер `medovaya`/`medovaya` (для отладки psql) |

Первый старт: собираются оба образа и поднимается PostgreSQL. Миграции
(`alembic upgrade head`) применяются автоматически при старте контейнера `api`
(см. `api/docker-entrypoint.sh`). Контейнер `widget` при старте индексирует
базу знаний `widget/knowledge/*.md` в памяти (без сети, <1 с).

### Первый запуск виджета: куда вписать LLM

Подключение к LLM **не захардкожено** — только через переменные окружения
(`.env` в корне → compose → `widget`). `.env` в git **не попадает**
(`.gitignore`).

```bash
# 1) создайте .env из шаблона:
cp compose.env.example .env        # Windows: copy compose.env.example .env

# 2) заполните строки подключения (единственное место):
LLM_BASE_URL=http://<host>:<port>/v1   # OpenAI-совместимый сервер (vLLM/LM Studio/llama.cpp)
LLM_MODEL=<имя модели>                  # напр. llama3.1:8b
LLM_API_KEY=<ключ, если сервер требует auth>   # можно оставить пустым

# 3) поднимайте стек:
docker compose up -d --build
```

В `.env` **без пробела после `=`**: `LLM_MODEL=llama3.1:8b`, а не
`LLM_MODEL= llama3.1:8b`.

**Имя модели** — спросить у сервера: `GET {LLM_BASE_URL}/models` отдаёт
список доступных для ключа моделей. Если хостовая сеть не видит сервер
(curl с хоста: HTTP 000/таймаут), а контейнеры видят — гонять запрос из
контейнера виджета (та же сеть, что у виджета):

```bash
docker compose exec -T widget python -c "import httpx,os; r=httpx.get(os.environ['LLM_BASE_URL'].rstrip('/')+'/models', headers={'authorization':'Bearer '+os.environ.get('LLM_API_KEY','')}, timeout=25); print(r.status_code, [m['id'] for m in r.json()['data']])"
```

Пока `LLM_*` не заполнены — стек поднимается с дефолтом
`http://host.docker.internal:11434/v1`, `/health/ready` отдаёт `503`
(`"llm": false`), а виджет в браузере показывает баннер
«Консультант временно недоступен… позвоните {телефон из site.ts}» —
лендинг и приём заявок при этом работают.

Полный список переменных виджета: `LLM_BASE_URL`, `LLM_MODEL`,
`LLM_API_KEY`, `EMBEDDING_MODEL` (пусто → локальный fallback-эмбеддер RAG),
`LLM_TIMEOUT`, `LLM_MAX_TOKENS`, `LLM_TEMPERATURE`, `RAG_TOP_K`,
`KNOWLEDGE_DIR`, `WIDGET_PORT`, `ENV`, `LOG_LEVEL`, `CORS_ORIGINS`
(дефолты — `widget/app/config.py`).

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

# виджет консультанта: вопрос про мёд → 200 {reply, sources, model}
curl -X POST http://localhost:3000/widget/api/v1/chat \
  -H 'Content-Type: application/json' \
  -d '{"message":"Сколько стоит липовый мёд?"}'
```

Переопределение портов/паролей — через `.env` в корне (шаблон `compose.env.example`):
`WEB_PORT`, `API_PORT`, `PG_PORT`, `POSTGRES_PASSWORD`, `WIDGET_PORT`,
`LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY`, `EMBEDDING_MODEL`, `CORS_ORIGINS`.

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

# терминал 2 — модуль консультации (LLM_* — из .env в корне или env-переменных)
cd widget
python -m venv .venv && .venv\Scripts\activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
# → http://localhost:8100, Swagger: http://localhost:8100/docs

# терминал 3 — фронт
cd web
npm install
npm run dev
# → http://localhost:3000
```

Запросы `POST /api/v1/orders` с лендинга в этом режиме идут через route
handler `web/src/app/api/[...path]/route.ts`, который проксирует их на
`API_PROXY_TARGET` (по умолчанию `http://localhost:8000`); запросы виджета
`POST /widget/api/v1/chat` — через `web/src/app/widget/[...path]/route.ts`
на `WIDGET_PROXY_TARGET` (по умолчанию `http://localhost:8100`) — CORS не нужен.

### Тесты API

```bash
cd api
pytest            # 9 тестов: 201/валидация 422/нормализация телефона/health (SQLite in-memory)
```

### Тесты модуля консультации

```bash
cd widget
pytest            # 44 теста: chat 200/422/502/503, RAG (чанкинг, поиск, эмбеддеры),
                  # типовые вопросы (test_faq: RAG top-1 + фрагменты канонических ответов,
                  # канон — widget_question.md в корне), health, OpenAPI — LLM/эмбеддинги
                  # мокаются (httpx.MockTransport), инфраструктура не нужна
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
├── compose.yaml        — docker compose: web + api + widget + postgres
├── compose.env.example — шаблон .env для compose (порты, пароли, LLM_*)
├── web/                — фронтенд (Next.js 16, App Router, Tailwind 4)
│   ├── src/
│   │   ├── app/
│   │   │   ├── api/[...path]/route.ts — прокси /api/* → API_PROXY_TARGET
│   │   │   ├── widget/[...path]/route.ts — прокси /widget/* → WIDGET_PROXY_TARGET
│   │   │   ├── layout.tsx              — метаданные, шрифты
│   │   │   ├── page.tsx                — секции + JSON-LD + <ChatWidget/>
│   │   │   └── globals.css             — дизайн-токены
│   │   ├── components/                 — секции лендинга (Header … Footer),
│   │   │                                chat-widget.tsx (виджет консультации)
│   │   └── lib/
│   │       ├── site.ts                 — контакты (плейсхолдеры)
│   │       ├── content.ts              — мёд, цены, отзывы, FAQ
│   │       └── api.ts                  — клиент API (submitOrder, sendChatMessage)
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
├── widget/               — модуль консультации (FastAPI, без БД)
│   ├── app/
│   │   ├── main.py       — create_app(settings, llm, kb) — DI
│   │   ├── chat/         — schemas, prompts, LlmClient (OpenAI-совместимый),
│   │   │                   ChatService (RAG → промпт → LLM), router (POST /chat)
│   │   ├── rag/          — chunking, load_knowledge, LlmEmbedder +
│   │   │                   NgramHashEmbedder (fallback), InMemoryKnowledgeStore
│   │   ├── health.py     — /health, /health/ready (LLM + docs_indexed)
│   │   └── config.py     — pydantic-settings (LLM_BASE_URL, LLM_MODEL, …)
│   ├── knowledge/        — база знаний RAG (honey/faq/delivery/orders/contacts .md)
│   ├── tests/            — pytest (MockTransport LLM/эмбеддингов, без сети)
│   └── Dockerfile        — python:3.12-slim, non-root, uvicorn
└── deploy/k8s/           — манифесты Kubernetes (namespace, web, api, HPA,
                            widget, ingress /api→api, /widget→widget)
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

## Архитектура консультации (виджет)

Браузер → `POST /widget/api/v1/chat` (web) → route handler
(`WIDGET_PROXY_TARGET`) → FastAPI `widget/` → RAG-поиск по
`knowledge/*.md` (чанки + векторы, косинус, top-K) → prompt с источниками →
локальная LLM (OpenAI-совместимый `{LLM_BASE_URL}/chat/completions`) →
`{reply, sources, model}`.

- **Отдельный бэкенд**: `widget/` не связан с `api/` (свой образ, порт 8100,
  нет БД); сбой LLM не влияет на приём заявок.
- **Строка подключения к LLM — в конфиге**: `LLM_BASE_URL`/`LLM_MODEL`/
  `LLM_API_KEY` — только через `.env` → compose (`.env` не в git).
- **Fallback-эмбеддер**: если `EMBEDDING_MODEL` не задан или сервер не отдаёт
  `/embeddings`, RAG переключается на локальный n-gram-hash эмбеддер
  (виджет работает, качество поиска ниже).
- **Деградация без LLM**: `/health/ready` → 503 `{llm: false}`; браузер видит
  баннер «консультант временно недоступен, позвоните…» — лендинг работает.
- **Диалоги не хранятся**: история (окно ≤6 сообщений) — в состоянии
  компонента и пересылается с запросом.

## Кастомизация (фронт)

- **Контакты** — `web/src/lib/site.ts`.
- **Контент** (сорта, цены, отзывы, FAQ) — `web/src/lib/content.ts`.
- **Цвета** — `@theme` в `web/src/app/globals.css`; **шрифты** — `web/src/app/layout.tsx`.
- **Реальные фото** — SVG-иллюстрации в `web/src/components/illustrations.tsx`;
  замените на `next/image` + `public/`.

## Деплой

- **Docker (единый хост)**: `docker compose up -d --build` за ингрессом/reverse-proxy.
- **Kubernetes**: манифесты в `deploy/k8s/` (namespace `medovaya`):
  web (Deployment ×2), api (Deployment + Service + **HPA 1–5**) и
  widget (Deployment + Service) за Ingress (`/api` → api, `/widget` → widget,
  `/` → web). `DATABASE_URL` — в Secret (`api-secret.example.yaml`),
  `LLM_*` — в Secret (`widget-secret.example.yaml`), образы и домен —
  подставить свои (`registry.example.com/medovaya/*`, `shop.example.com`).
- **Vercel/статик**: фронт статичен (SSG), но приём заявок нужен API —
  Vercel только как опция для витрины; заявки идут через `API_PROXY_TARGET`.
