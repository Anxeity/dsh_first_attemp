# Инструкция по локальному запуску

Проект «Медовая слобода»: лендинг (Next.js, `web/`) + API приёма заявок
(FastAPI, `api/`) + модуль консультации клиентов (FastAPI + RAG + LLM,
`widget/`) + MCP-адаптер заказов (FastMCP, `mcp/`) + PostgreSQL.

## Способ 1: Docker Compose (рекомендуется)

Один запуск — веб, API и база данных:

```bash
docker compose up --build
```

| Сервис   | Адрес | Что там |
|----------|-------|---------|
| `web`    | http://localhost:3000 | лендинг; форма заявок отправляется на `POST /api/v1/orders`, сорта в форме — из `GET /api/v1/honeys` |
| `api`    | http://localhost:8000 | FastAPI: `/health`, `/health/ready`, `/api/v1/orders`, `GET /api/v1/honeys`, Swagger — http://localhost:8000/docs |
| `widget` | http://localhost:8100 | Консультант: `/health`, `/health/ready`, `/api/v1/chat`, OpenAPI — http://localhost:8100/docs; заказы из чата — через MCP (модуль `mcp/`) |
| `mcp`    | http://localhost:8200 | MCP-сервер (streamable HTTP) на `http://localhost:8200/mcp`: инструменты `create_order`, `list_honeys` → REST `api/`; `/health`, `/health/ready` |
| `postgres` | localhost:5432 | БД `medovaya`, юзер `medovaya`/`medovaya` (для отладки psql) |

Первый старт: собираются оба образа и поднимается PostgreSQL. Миграции
(`alembic upgrade head`, включая 0002 — таблица `honeys` с сидом сортов)
применяются автоматически при старте контейнера `api`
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
`KNOWLEDGE_DIR`, `MCP_URL` (дефолт `http://localhost:8200/mcp`),
`MCP_TIMEOUT`, `ENABLE_TOOL_CALLING` (аварийный выключатель tool-calling),
`WIDGET_PORT`, `ENV`, `LOG_LEVEL`, `CORS_ORIGINS`
(дефолты — `widget/app/config.py`).

Остановка:

```bash
docker compose down          # контейнеры и сеть (данные БД остаются в volume pgdata)
docker compose down -v       # + удаление данных БД
```

Проверка работы (E2E):

```bash
# каталог сортов с ценами (таблица honeys в БД)
curl http://localhost:3000/api/v1/honeys
# → 200 [ {id, name, origin, description, price500, price1000, color, badge}, ... ]

curl -X POST http://localhost:3000/api/v1/orders \
  -H 'Content-Type: application/json' \
  -d '{"name":"Тест","phone":"+7 900 123-45-67","honey":"Липовый"}'
# → 201 {"id": "...", "created_at": "..."}

docker compose exec postgres psql -U medovaya -d medovaya -c 'SELECT * FROM orders;'
docker compose exec postgres psql -U medovaya -d medovaya -c 'SELECT id, name, price_500 FROM honeys ORDER BY price_500;'

# виджет консультанта: вопрос про мёд → 200 {reply, sources, model}
curl -X POST http://localhost:3000/widget/api/v1/chat \
  -H 'Content-Type: application/json' \
  -d '{"message":"Сколько стоит липовый мёд?"}'

# MCP-адаптер: health/readiness
curl http://localhost:8200/health          # → {"status":"ok"}
curl http://localhost:8200/health/ready    # → 200 {"status":"ready"}, если api/ отвечает
```

Заказ через чат-виджет (кнопка «Создать заказ» или сообщение
«Хочу заказать мёд»): консультант уточняет имя/телефон/сорт и создаёт
заявку через MCP (модуль `mcp/` → `POST /api/v1/orders` у `api/`).
Проверка записи — тем же psql, что выше. Подробности — в секции
«MCP: подключение и работа» ниже.

Переопределение портов/паролей — через `.env` в корне (шаблон `compose.env.example`):
`WEB_PORT`, `API_PORT`, `PG_PORT`, `POSTGRES_PASSWORD`, `WIDGET_PORT`, `MCP_PORT`,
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
# MCP-клиент по дефолту ходит на http://localhost:8200/mcp (MCP_URL)

# терминал 3 — MCP-адаптер (отдельный модуль mcp/, без БД)
cd mcp
python -m venv .venv && .venv\Scripts\activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
# → http://localhost:8200/mcp (MCP, streamable HTTP), /health, /health/ready
# дефолт API_BASE_URL — http://localhost:8000

# терминал 4 — фронт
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
pytest            # 13 тестов: orders 201/валидация 422/нормализация телефона,
                   # honeys (GET /api/v1/honeys: схема, порядок по цене, сид,
                   # пустая таблица), health (SQLite in-memory)
```

### Тесты модуля консультации

```bash
cd widget
pytest            # 53 теста: chat 200/422/502/503, RAG (чанкинг, поиск, эмбеддеры),
                  # tool-calling (tool_call → MCP-клиент → role:tool), MCP-клиент
                  # (реальный протокол против фейкового FastMCP), типовые вопросы,
                  # health, OpenAPI — LLM/эмбеддинги/MCP мокаются, сеть не нужна
```

### Тесты MCP-адаптера

```bash
cd mcp
pytest            # 7 тестов: настоящий MCP-клиент (SDK) против реального
                   # приложения mcp/ (ASGITransport): initialize → tools/list →
                   # tools/call; 422 от api/ → isError; api down → isError;
                   # /health, /health/ready (503 без api/) — сеть и БД не нужны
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
├── compose.yaml        — docker compose: web + api + widget + mcp + postgres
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
│   │   ├── main.py       — create_app(repository, honey_repository) (DI)
│   │   ├── api/v1/orders.py — POST /api/v1/orders
│   │   ├── api/v1/honeys.py — GET /api/v1/honeys (каталог сортов)
│   │   ├── models/       — ORM (orders, honeys)
│   │   ├── schemas/      — pydantic (валидация + нормализация телефона)
│   │   ├── storage/      — OrderRepository, HoneyRepository (Protocol) +
│   │   │                   SQLAlchemy-реализации
│   │   ├── health.py     — /health, /health/ready
│   │   └── config.py     — pydantic-settings (ENV, DATABASE_URL, …)
│   ├── alembic/          — миграции (0001_create_orders, 0002_create_honeys:
│   │                       таблица + сид сортов из web/src/lib/content.ts)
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
├── mcp/                  — MCP-адаптер заказов (FastMCP, без БД, порт 8200)
│   ├── app/
│   │   ├── main.py       — create_app(api_client): КОРНЕВОЙ MCP-app + /health*
│   │   ├── mcp_server.py — FastMCP: инструменты create_order, list_honeys
│   │   ├── api_client.py — REST-клиент api/ (httpx)
│   │   ├── health.py     — /health, /health/ready (ready — только если api/ жив)
│   │   └── config.py     — pydantic-settings (API_BASE_URL, API_TIMEOUT, …)
│   ├── tests/            — pytest: реальный MCP-клиент (ASGITransport, без сети)
│   └── Dockerfile        — python:3.12-slim, non-root, uvicorn app.main:app :8200
└── deploy/k8s/           — манифесты Kubernetes (namespace, web, api, HPA,
                            widget, mcp, ingress /api→api, /widget→widget)
```

## Архитектура приёмки заявок

Браузер → `POST /api/v1/orders` (web) → route handler (Next.js) →
`API_PROXY_TARGET` → FastAPI (валидация pydantic, нормализация телефона) →
SQLAlchemy → PostgreSQL (таблица `orders`, UUID PK).

Вторая ветка — чат-виджет: кнопка «Создать заказ» → сообщение
«Хочу заказать мёд» → `widget/` (LLM уточняет имя/телефон/сорт,
tool-calling) → MCP (`mcp/`, streamable HTTP) → `POST /api/v1/orders`
у `api/` → тот же путь валидации и записи.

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
- **Заказы из чата — через MCP**: LLM (tool-calling) вызывает инструменты
  `create_order`/`list_honeys`; исполняются в модуле `mcp/` (порт 8200),
  который ходит REST в `api/`. При сбое `mcp/` или `api/` консультант
  сообщает об этом и направляет к форме на сайте (чат не падает);
  аварийный выключатель — `ENABLE_TOOL_CALLING=false`.
- **Строка подключения к LLM — в конфиге**: `LLM_BASE_URL`/`LLM_MODEL`/
  `LLM_API_KEY` — только через `.env` → compose (`.env` не в git).
- **Fallback-эмбеддер**: если `EMBEDDING_MODEL` не задан или сервер не отдаёт
  `/embeddings`, RAG переключается на локальный n-gram-hash эмбеддер
  (виджет работает, качество поиска ниже).
- **Деградация без LLM**: `/health/ready` → 503 `{llm: false}`; браузер видит
  баннер «консультант временно недоступен, позвоните…» — лендинг работает.
- **Диалоги не хранятся**: история (окно ≤6 сообщений) — в состоянии
  компонента и пересылается с запросом.

## MCP: подключение и работа

**Что это.** `mcp/` — отдельный модуль (порт 8200, без БД): MCP-сервер
(FastMCP, streamable HTTP) с эндпоинтом `http://localhost:8200/mcp`
и роутами `/health`, `/health/ready`. Инструменты:

- `list_honeys()` — каталог сортов с ценами (`GET /api/v1/honeys` у api/);
- `create_order(name, phone, honey, comment?)` — заявка
  (`POST /api/v1/orders` у api/).

Модуль — протокольный адаптер «MCP ⇄ REST»: валидация и БД — только в
`api/` (единственный владелец данных). Единственный потребитель в стеке —
`widget/` (консультант). В ингресс `/mcp` **не** публикуется — браузер к
нему не ходит; порт 8200 опубликован в compose для отладки с хоста.

### Проверка в стеке

```bash
curl http://localhost:8200/health         # → {"status": "ok"}
curl http://localhost:8200/health/ready    # → 200, если api/ отвечает; 503 — если нет
```

### Работа с инструментами

Прямо «вручную» (curl) `/mcp` гонять не стоит — это JSON-RPC + сессия +
SSE. Два рабочих способа:

**1) MCP Inspector (GUI).**

```bash
npx @modelcontextprotocol/inspector
```

В открывшейся странице: URL `http://localhost:8200/mcp`, транспорт
**Streamable HTTP** → Connect. Вкладка Tools: `list_honeys` (без аргументов)
и `create_order` (`name`, `phone` `+7 …`, `honey`, опц. `comment`).

**2) Python-скрипт (SDK уже в образе `mcp/`).** Запускать из контейнера
(та же сеть/зависимости, что у модуля):

```bash
# файл mcp-smoke.py (сохраните в корне проекта):
import asyncio, json

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

async def main() -> None:
    async with streamablehttp_client("http://localhost:8200/mcp") as (
        read, write, _sid,
    ):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            print("tools:", [t.name for t in tools.tools])
            result = await session.call_tool("list_honeys", {})
            for h in json.loads(result.content[0].text):
                print(f"  {h['name']}: {h['price500']} / {h['price1000']} rub.")
            result = await session.call_tool(
                "create_order",
                {"name": "MCP Smoke", "phone": "+7 900 123-45-67", "honey": "Липовый"},
            )
            print("create_order:", result.content[0].text)

asyncio.run(main())
```

```bash
# запуск из контейнера mcp (см. CONTEXT.md §9.8):
docker cp mcp-smoke.py medovaya-sloboda-mcp-1:/tmp/
docker compose exec -T mcp python /tmp/mcp-smoke.py
# → tools: ['create_order', 'list_honeys']
# → 4 сорта с ценами (из БД, миграция 0002)
# → create_order: {"id": "…", "created_at": "…"}
```

Запись заказа проверяется в БД:

```bash
docker compose exec postgres psql -U medovaya -d medovaya \
  -c 'SELECT id, name, phone, honey, created_at FROM orders ORDER BY created_at DESC LIMIT 3;'
```

### Сценарий создания заказа через виджет (E2E)

1. Открыть лендинг (`:3000`), нажать плашку чата, кнопку **«Создать заказ»**
   (или написать «Хочу заказать мёд»).
2. Консультант уточнит имя, телефон и сорт (цены/сорта — из `list_honeys`).
3. LLM вызовет `create_order` → MCP → `api/` → запись в `orders`;
   в чате — подтверждение с номером заявки.

Проверка того же сценария без браузера (тело — из файла):

```bash
printf '{"message": "Хочу заказать мёд"}' > chat-order.json
curl -X POST http://localhost:3000/widget/api/v1/chat \
  -H 'Content-Type: application/json' --data @chat-order.json
```

### Локальный запуск без Docker

См. «Способ 2»: терминал `cd mcp && venv && pip install -r
requirements-dev.txt && uvicorn app.main:app --reload` → `:8200`
(дефолт `API_BASE_URL=http://localhost:8000`); у виджета —
`MCP_URL=http://localhost:8200/mcp` (совпадает с дефолтом). Тесты:
`cd mcp && pytest` (без сети, ASGITransport + MockTransport).

## Кастомизация (фронт)

- **Контакты** — `web/src/lib/site.ts`.
- **Контент** (сорта, цены, отзывы, FAQ) — `web/src/lib/content.ts`.
  Сорта/цены для **заказов** живут в БД `honeys` (сид — миграция 0002,
  данные из `content.ts`): форма лендинга грузит их из `GET /api/v1/honeys`
  (fallback — `content.ts`), чат — через MCP `list_honeys`. Смена цен:
  новая дата-миграция + правка `content.ts` + сверка `widget/knowledge/`.
- **Цвета** — `@theme` в `web/src/app/globals.css`; **шрифты** — `web/src/app/layout.tsx`.
- **Реальные фото** — SVG-иллюстрации в `web/src/components/illustrations.tsx`;
  замените на `next/image` + `public/`.

## Деплой

- **Docker (единый хост)**: `docker compose up -d --build` за ингрессом/reverse-proxy.
- **Kubernetes**: манифесты в `deploy/k8s/` (namespace `medovaya`):
  web (Deployment ×2), api (Deployment + Service + **HPA 1–5**),
  widget (Deployment + Service) и mcp (Deployment + Service, наружу
  не публикуется) за Ingress (`/api` → api, `/widget` → widget,
  `/` → web). `DATABASE_URL` — в Secret (`api-secret.example.yaml`),
  `LLM_*` — в Secret (`widget-secret.example.yaml`), образы и домен —
  подставить свои (`registry.example.com/medovaya/*`, `shop.example.com`).
- **Vercel/статик**: фронт статичен (SSG), но приём заявок нужен API —
  Vercel только как опция для витрины; заявки идут через `API_PROXY_TARGET`.
