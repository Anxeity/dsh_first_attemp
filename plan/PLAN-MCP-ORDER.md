# План этапа 5: MCP — отдельный модуль + сорта мёда в БД + заказ через виджет

> **Статус:** в работе (28.11.2026).
> **Решения владельца:** MCP-сервер — **отдельный модуль** `mcp/` (не роутер
> внутри `api/`); создание заказа из чата виджета — **LLM tool calling**
> (кнопка «Создать заказ» → сообщение «Хочу заказать мёд» → консультант
> диалогом уточняет данные и создаёт заказ через MCP-инструменты основного
> бэкенда); сорта мёда — **таблица БД `honeys`**, сид — данными с фронта
> (`web/src/lib/content.ts`); выпадающий список сорта в форме заказа —
> обращается к новому эндпоинту `GET /api/v1/honeys`.
> **Предыдущий этап:** `plan/PLAN-ENRICH-RAG.md` (этап 4).

## 1. Цель

1. Основной бэкенд возвращает список сортов мёда с ценами:
   `GET /api/v1/honeys` (таблица `honeys` + миграция 0002 с сидом
   из данных фронта).
2. Форма заказа лендинга грузит сорта из этого эндпоинта; при недоступности
   API — fallback на статичный список `content.ts`.
3. Кнопка «Создать заказ» в чат-виджете: заказ создаётся через
   **tool calling** — LLM диалогом уточняет имя/телефон/сорт, затем
   инструмент `create_order` исполняется через **MCP** (streamable HTTP)
   к основному бэкенду.
4. MCP — отдельный модуль `mcp/`: свой образ, порт 8200, тесты;
   протокольный адаптер «MCP ⇄ REST api/» (без БД и бизнес-логики).

## 2. Архитектура

```
Браузер (лендинг)
  ├─ GET  /api/v1/honeys          (форма заказа: выпадающий список сортов)
  ├─ POST /api/v1/orders          (форма сайта — как раньше)
  └─ POST /widget/api/v1/chat     (кнопка «Создать заказ» → сообщение
                                    «Хочу заказать мёд» → диалог)
        ▼
web (Next.js) ── route-handler-прокси ──┬── api/ (FastAPI, PostgreSQL)
        │                                │     ├─ orders (как раньше)
        ▼                                │     └─ GET /api/v1/honeys (таблица honeys)
widget/ (консультант: RAG + LLM)        │
  tool calling: LLM уточняет имя/телефон/сорт,
  затем tool_call
        ▼ (MCP, streamable HTTP)
mcp/ (ОТДЕЛЬНЫЙ модуль, :8200, без БД)
  FastMCP @ /mcp: create_order, list_honeys
        │ REST httpx
        └──────────► api/ (единственный владелец валидации и БД)
```

- MCP-эндпоинт — `http://<mcp>:8200/mcp`; наружу (ингресс) **не
  публикуется** — потребитель только виджет (внутренняя сеть).
- `mcp/` — тонкий адаптер: валидация (`normalize_phone`), хранение и
  каталог — только в `api/` (правило 4 CONTEXT.md); модуль ходит
  `POST /api/v1/orders` и `GET /api/v1/honeys` через httpx.

## 3. `api/`: таблица `honeys` + `GET /api/v1/honeys`

### 3.1 Схема

Таблица `honeys` (сид — массив `honeys` из `web/src/lib/content.ts`
дословно):

| Колонка | Тип | Значения |
|---|---|---|
| `id` (PK) | String(50) | канонические id фронта: `linden`, `acacia`, `buckwheat`, `pine` |
| `name` | String(100) NOT NULL | «Липовый», «Акациевый», «Гречишный», «Сосновый» |
| `origin` | String(200) NOT NULL | «с липовых бров, май», … |
| `description` | Text NOT NULL | описание сорта из `content.ts` |
| `price_500` | Integer NOT NULL | 550 / 590 / 490 / 420 ₽ |
| `price_1000` | Integer NOT NULL | 990 / 1050 / 870 / 740 ₽ |
| `color` | String(7) NOT NULL | hex для UI (`#f5b301`, …) |
| `badge` | String(50) NULL | «Хит» (липовый) |

Без FK `orders.honey → honeys`: в заявке остаётся свободная строка
(легитимно «Несколько сортов»), формат `orders` не меняется.

### 3.2 Файлы

- `alembic/versions/0002_create_honeys.py` — `revision "0002"` /
  `down_revision "0001"`: `create_table honeys` + `op.bulk_insert` 4 строк
  (сид); `downgrade` — `drop_table`. Применяется автоматически в Docker
  (entrypoint `alembic upgrade head`); в k8s — вручную один раз до скейла
  (правило 6).
- `app/models/honey.py` — `Honey(Base)`; экспорт в `models/__init__.py`.
- `app/storage/base.py` — `HoneyRecord` (dataclass) + `HoneyRepository`
  (Protocol): `list() -> list[HoneyRecord]` (порядок `price_500 ASC`),
  `upsert(records)` (идемпотентно; SELECT по id → INSERT/UPDATE; без
  диалектных `ON CONFLICT` — PG и SQLite in-memory).
- `app/storage/sqlalchemy.py` — `SqlAlchemyHoneyRepository`.
- `app/schemas/honey.py` — `HoneyRead`: `id, name, origin, description,
  price500, price1000, color, badge?` (имена полей — как у `Honey`
  из `content.ts`).
- `app/api/v1/honeys.py` — `GET /api/v1/honeys` → 200 `list[HoneyRead]`
  (пустой список, если таблица пуста — фронт делает fallback).
- `app/deps.py` — `get_honey_repository`; `app/main.py` —
  `create_app(repository=None, honey_repository=None)` (в продакшене —
  один engine на оба репозитория).

## 4. `mcp/`: отдельный модуль (MCP ⇄ REST)

### 4.1 Структура

```
mcp/
  Dockerfile              # python:3.12-slim, non-root (1000), uvicorn app.main:app :8200,
                          # build-арги PIP_INDEX_URL/PIP_RETRIES/PIP_TIMEOUT (сеть)
  .dockerignore, requirements.txt, requirements-dev.txt
  app/
    main.py               # create_app(api_client=None) — КОРНЕВОЙ MCP-app + /health*
    config.py             # Settings: API_BASE_URL (def. http://localhost:8000),
                          # API_TIMEOUT (15), ENV, LOG_LEVEL
    api_client.py         # ApiHttpClient: list_honeys(), create_order(), ready();
                          # ApiError (4xx/5xx api)
    mcp_server.py         # build_mcp_server(api_client) → FastMCP("medovaya-api",
                          # streamable_http_path="/mcp"): инструменты create_order,
                          # list_honeys (ошибки api → RuntimeError → isError в MCP)
    health.py             # make_health_routes(api_client): /health, /health/ready
                          # (ready=200 только если api/ отвечает, иначе 503)
  tests/
    conftest.py           # мок api/ (FastAPI + ASGITransport), фабрика MCP-клиента
    test_mcp.py           # реальный MCP-клиент (SDK): initialize → tools/list →
                          # tools/call; 422 → isError; api down → isError; health
```

### 4.2 Технические решения (проверено на mcp==1.20.0 + starlette 0.47.3)

- **MCP-app — КОРНЕВОЕ ASGI-приложение** (`server.streamable_http_app()`),
  а НЕ mount под FastAPI: lifespan под-приложения не выполняется
  (`RuntimeError: Task group is not initialized`). `/health` и
  `/health/ready` добавляются в него же (`app.routes.append(Route(...))`).
  Starlette'овские роуты не конвертят dict — health возвращает
  `JSONResponse` явно.
- **Тесты**: `httpx.ASGITransport` не запускает lifespan → в фабрике
  клиента вручную `async with app.router.lifespan_context(app):`
  (аналог uvicorn).
- **Пины**: `mcp==1.20.0` использует приватный pydantic-API
  `eval_type_backport` (удалён в pydantic 2.14) → в `mcp/` и `widget/`
  зафиксировано `pydantic==2.11.7` (иначе ImportError при импорте mcp;
  актуально для Docker-сборки).
- MCP-эндпоинт — `/mcp` (default path FastMCP); наружу не публикуется.

## 5. `widget/`: tool calling + MCP-клиент

- `app/orders/mcp_client.py` — `McpOrderClient`: сессия MCP на каждый
  вызов (`streamablehttp_client` + `ClientSession`),
  `call_tool(name, args) → str`; `McpUnavailableError` (сеть/протокол),
  `McpToolError` (isError — текст причины для LLM).
- `app/orders/tools.py` — определения инструментов в OpenAI-формате
  (`create_order`, `list_honeys`) + маппинг на MCP-имена.
- `app/chat/llm.py` — `complete(messages, tools=None) → Completion{content,
  tool_calls}` (парсинг `tool_calls`, `arguments` как JSON-строка/объект).
- `app/chat/service.py` — цикл tool-calling (макс. 5 раундов):
  tool_call → `McpOrderClient` → результат (текст, включая ошибку) →
  `role: tool` → LLM. Инструменты подключаются, только если
  `ENABLE_TOOL_CALLING` (true; аварийный выключатель).
- `app/chat/prompts.py` — секция: данные заказа (имя/телефон/сорт)
  собирать диалогом; сорта и цены — только из `list_honeys`; после
  `create_order` назвать номер; при ошибке/недоступности — направить
  к форме на сайте; оплата при получении.
- `app/config.py` — `MCP_URL` (def. `http://localhost:8200/mcp`),
  `MCP_TIMEOUT` (15), `ENABLE_TOOL_CALLING` (true).
- `requirements.txt` — `+ mcp==1.20.0`, `pydantic==2.11.7` (см. 4.2).
- Тесты `test_mcp_client.py` (реальный протокол MCP против фейкового
  FastMCP через ASGITransport + `lifespan_context`) и `test_chat_orders.py`
  (цикл tool-calling в ChatService с фейковым MCP-клиентом). Старые 44
  теста — без изменений.

## 6. `web/`: форма заказа + кнопка в виджете

- `src/lib/api.ts` — `Honey` (схема = ответ `GET /api/v1/honeys`),
  `fetchHoneys()` (cache no-store; при неудаче — ApiError).
- `src/components/order-form.tsx` — выпадающий список сортов грузится из
  endpoint на монтирование; при неудаче — fallback на статичный
  `content.ts` (деградация, форма не ломается); нормализация выбранного
  сорта, если его нет в списке из БД.
- `src/components/chat-widget.tsx` — кнопка **«Создать заказ»**
  (над полем ввода; disabled во время отправки; aria-атрибуты) →
  отправляет сообщение «Хочу заказать мёд» в обычный чат-пайплайн;
  GREETING — с упоминанием кнопки.
- Проверки: `npm run lint`, `npm run build`.

## 7. Инфраструктура

- `compose.yaml` — сервис `mcp` (build `./mcp`, порт `${MCP_PORT:-8200}:8200`,
  env `API_BASE_URL=http://api:8000`, `depends_on: [api]`); `widget` —
  `+ MCP_URL=http://mcp:8200/mcp`, `depends_on: +mcp`.
- `compose.env.example` — `+MCP_PORT=8200`.
- `deploy/k8s/` — `mcp-deployment.yaml` (non-root, readiness
  `/health/ready` ждёт api/), `mcp-service.yaml` (ClusterIP 8200),
  `mcp-configmap.yaml` (`API_BASE_URL: http://api:8000`);
  `widget-configmap.yaml` — `+MCP_URL: http://mcp:8200/mcp`.
  **Ингресс не меняется** (`/mcp` наружу не публикуется).
- Сборка `mcp/` и `widget/` при недоступном pypi.org — с build-аргом:
  `--build-arg PIP_INDEX_URL=https://mirrors.aliyun.com/pypi/simple`.

## 8. Шаги

| # | Шаг | Результат |
|---|-----|-----------|
| 0 | `plan/PLAN-MCP-ORDER.md` (этот документ) | план зафиксирован |
| 1 | `api/`: модель `Honey`, миграция `0002` (таблица + сид из `content.ts`), `HoneyRepository` (+`upsert`), `HoneyRead`, `GET /api/v1/honeys`, DI | схема + данные |
| 2 | `api/`: `tests/test_honeys.py` (+сид в `conftest`); pytest | 13 зелёных |
| 3 | `mcp/`: каркас (config, create_app, health) + `api_client` + `mcp_server` (2 инструмента) + Dockerfile | модуль поднимается |
| 4 | `mcp/`: тесты (реальный MCP-клиент: tools/list, create_order → api, 422 → isError, api down, health) | 7 зелёных |
| 5 | `widget/`: `McpOrderClient` + tool-calling (llm/service/prompts/config) + тесты | 53 зелёных (44 + 9) |
| 6 | `web/`: `fetchHoneys`, select из endpoint (fallback `content.ts`), кнопка «Создать заказ»; lint + build | фронт согласован |
| 7 | `compose.yaml`, `compose.env.example`, `deploy/k8s/` (mcp-манифесты, `MCP_URL` у widget) | стек одной командой |
| 8 | E2E: `docker compose up -d --build`; `alembic current`=0002; psql `honeys` (4 строки); `GET :3000/api/v1/honeys` → 200; `:8200/health/ready` → 200; MCP-смоук из контейнера; живой сценарий «Хочу заказать мёд» через `:3000/widget/api/v1/chat` → запись в `orders`; регрессия `POST /api/v1/orders` + FAQ-чат | E2E зелёный |
| 9 | Доки: `LOCAL_DEV.md` (секция «MCP: подключение и работа»), `CONTEXT.md`, `README.md`; коммиты | git (пуш — владельцу) |

## 9. DoD

- [ ] `plan/PLAN-MCP-ORDER.md` зафиксирован; `mcp/` — отдельный модуль
      (свои app/requirements/Dockerfile/tests, общего кода с `api/`
      и `widget/` нет)
- [ ] Таблица `honeys` в Postgres: 4 строки = `content.ts`;
      `alembic current` = `0002`; миграция применяется entrypoint'ом
      при `docker compose up`
- [ ] `GET /api/v1/honeys` → 200, данные из БД, схема = `Honey` фронта
- [ ] `api/`: pytest зелёный (13); `mcp/`: pytest зелёный (7);
      `widget/`: pytest зелёный (53)
- [ ] Форма лендинга: сорта из endpoint; при сбое API — fallback
- [ ] Кнопка «Создать заказ» → диалог → заказ создан через MCP (запись
      в Postgres); при сбое mcp/api — консультант направляет на форму
      (чат не падает)
- [ ] `web/`: lint + build ✓
- [ ] `docker compose up --build`: 5 сервисов (web, api, widget, mcp,
      postgres); `:8200/health/ready` → 200
- [ ] Инструменты MCP доступны из хоста: Inspector (`:8200/mcp`,
      Streamable HTTP) и Python-скрипт — `list_honeys` отдаёт 4 сорта из
      БД, `create_order` создаёт запись (видна в psql)
- [ ] `LOCAL_DEV.md`: секция «MCP: подключение и работа» (проверки,
      Inspector, скрипт, сценарий заказа через виджет, локальный
      запуск без Docker)

## 10. Ключевые решения

- **MCP отдельно от `api/`** (решение владельца): изоляция сбоев и
  жизненных циклов; `mcp/` — тонкий адаптер «MCP ⇄ REST api/»,
  данные/валидация/БД — только в `api/` (правило 4 CONTEXT.md).
- **Сорта — таблица `honeys`**, сид — миграцией 0002 (не скриптом):
  единственная точка правды при развёртывании (Docker entrypoint и
  ручной `alembic upgrade head` дают одинаковую БД). `content.ts` —
  витрина SSG (при `next build` api-контейнера нет) и fallback формы.
  Смена цен/сортов: новая дата-миграция + правка `content.ts` + сверка
  `widget/knowledge/honey.md`.
- **Строковый PK `id` из фронта** (`linden/acacia/buckwheat/pine`) —
  канонические id не дублируются; в ответе API — те же имена полей,
  что в `content.ts` (минимальная диффузия фронта).
- **Tool-calling** зависит от поддержки моделью/сервером `Qwen3.8-27B`
  (tool-use-парсер vLLM): проверяется в E2E. Не поддерживает →
  `ENABLE_TOOL_CALLING=false` — деградация: кнопка работает, но
  консультант направляет к форме сайта.
- **MCP-сессия на каждый вызов** (без пула) — просто при малом QPS.
- **`pydantic==2.11.7`** в `mcp/` и `widget/` — обязательное
  сопровождение `mcp==1.20.0` (см. 4.2).

## 11. Риски

1. LLM-сервер не поддерживает tool-calling → деградация (п. 10);
   решение — по итогам E2E (шаг 8).
2. MCP SDK 1.20.0: при teardown сессии логится `ClosedResourceError`
   (SSE writer/message router) — безвредно (проверено: сценарий
   завершается с кодом 0); не влияет на ответы.
3. Цены — плейсхолдеры до релиза (TODO `content.ts`): единый канон —
   БД `honeys` (сид 0002).
4. `llm_max_tokens=512`: если E2E покажет обрезанные tool-ответы —
   подниму дефолт `LLM_MAX_TOKENS` в конфиге виджета.