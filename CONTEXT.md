# CONTEXT — контекст проекта для будущих сессий

> **Назначение файла:** единая точка входа для AI-агента или разработчика,
> возвращающегося к проекту. Прочитать этот файл ДО начала работы.
> Дата актуальности: 28.11.2026 (после этапа 4 — обогащение RAG типовыми
> вопросами; живой LLM подключён; пуш завершён).
> Перед работой перечитать секцию 2 и `git log --oneline`.

## 1. Что это за проект

Монорепо **«Медовая слобода»**: одностраничный лендинг для продажи мёда
с собственной пасеки (русский, mobile-first) + бэкенд приёма заявок.

- **`web/`** — Next.js 16 (SSG, `output: standalone`). Форма заявок
  отправляет `POST /api/v1/orders`, виджет консультации —
  `POST /widget/api/v1/chat` — через route handler-прокси.
- **`api/`** — FastAPI: приём заявок → PostgreSQL (таблица `orders`).
- **`widget/`** — модуль консультации (отдельный бэкенд, без БД): FastAPI,
  собственный RAG (`knowledge/*.md`) + локальная LLM через
  OpenAI-совместимый протокол (`LLM_BASE_URL` в `.env`), OpenAPI/Swagger.
- **`compose.yaml`** — локальный запуск одним стекком (web+api+widget+pg);
  **`deploy/k8s/`** — манифесты Kubernetes (HPA, ingress `/api`, `/widget`).
- **Remote:** `git@github.com:Anxeity/dsh_first_attemp.git` (ветка `main`).

## 2. Текущее состояние (28.11.2026)

- [x] **Этап 1 — лендинг** (10/10 шагов `plan/PLAN.md`): SSG, SEO, а11y
- [x] **Этап 2 — бэкенд** (план `plan/PLAN-BACKEND.md`):
  - [x] Монорепо: фронт в `web/`, бэк в `api/` (git mv с сохранением истории)
  - [x] `POST /api/v1/orders` — валидация pydantic, нормализация телефона
    (`8…/7…/+7…` → `+7XXXXXXXXXX`), ответ `201 {id, created_at}`
  - [x] SQLAlchemy 2.0 + Alembic (миграция `0001_create_orders`), PostgreSQL 16
  - [x] Прокси web → api: **route handler** `web/src/app/api/[...path]/route.ts`
    (читает `API_PROXY_TARGET` в рантайме; rewrites НЕ используются — они
    «зашиваются» в билд и не подхватывают переменные контейнера)
  - [x] `docker compose up --build`: web :3000, api :8000, postgres :5432;
    **E2E проверен** (201 через web-прокси + запись в `orders` в psql)
  - [x] Тесты API: **pytest 9/9** (SQLite in-memory + StaticPool)
  - [x] k8s: `deploy/k8s/` (namespace `medovaya`, web ×2, api + HPA 1–5,
    ingress `/api`→api; пробы `/health`, `/health/ready`)
  - [x] Документация: `LOCAL_DEV.md` переписана под compose; этот файл
- [x] **Этап 3 — модуль консультации** (план `plan/PLAN-WIDGET.md`):
  - [x] Отдельный бэкенд `widget/` (свой образ, порт 8100, без БД, DI
    `create_app(settings, llm, kb)`), `POST /api/v1/chat` →
    `200 {reply, sources, model}` / 422 / 502 / 503
  - [x] Свой RAG: `knowledge/*.md` (4 документа) → чанки → векторы →
    косинусный поиск; `LlmEmbedder` (OpenAI-совместимый `/embeddings`) +
    `NgramHashEmbedder` — локальный fallback, если сервер без эмбеддингов
  - [x] LLM — OpenAI-совместимый `{LLM_BASE_URL}/chat/completions` на
    `httpx` (без SDK); **строка подключения — в конфиге**: `LLM_BASE_URL`/
    `LLM_MODEL`/`LLM_API_KEY` — только через `.env` → compose (`.env` в git
    не попадает; `compose.env.example` — шаблон с пустыми значениями)
  - [x] OpenAPI 3.1 + Swagger (`/docs`) — тесты контрактны
  - [x] Тесты: **pytest 30/30** (MockTransport LLM/эмбеддингов, без сети)
  - [x] Виджет-UI в `web/`: `chat-widget.tsx` (плавающая кнопка, чат,
    typing, а11y), `sendChatMessage()` в `lib/api.ts`, прокси
    `/widget/[...path]` → `WIDGET_PROXY_TARGET` (правило 6.7 — route handler)
  - [x] compose: сервис `widget` (host-gateway для `host.docker.internal`);
    web: `WIDGET_PROXY_TARGET=http://widget:8100`
  - [x] k8s: `widget-deployment/service/configmap/secret.example`,
    ingress `/widget` → widget
  - [x] **E2E через docker**: `docker compose up -d` → web :3000 (лендинг
    200), widget :8100 (`/health` 200, `/health/ready` 503 `{llm: false,
    docs_indexed: 10}` — RAG проиндексирован, fallback-эмбеддер), прокси
    `POST :3000/widget/api/v1/chat` → 503 с баннером (LLM не подключён —
    деградация как спроектировано); регрессия `POST :3000/api/v1/orders` →
    201 + запись в Postgres. Живой ответ LLM — после заполнения `LLM_*` в
    `.env` (проверка: `curl -X POST
    http://localhost:3000/widget/api/v1/chat -H 'Content-Type: application/json'
    -d '{"message":"Сколько стоит липовый мёд?"}'` → `200 {reply, sources}`)
  - [x] **Живой LLM (28.11.2026)**: `.env` → `LLM_MODEL=Qwen3.8-27B` (единственная
    модель, доступная под ключом — список получен через `GET /models` из
    контейнера виджета, т.к. хост сервер не видит); `docker compose up -d
    widget` → `/health/ready` `200 {"llm": true, "docs_indexed": 10}`; E2E:
    «Сколько стоит 500 граммов липового мёда?» → `200`, верная цена (550 ₽),
    RAG-источники, ~4 c. Убраны пробелы после `=` в `.env`
  - [x] `widget/Dockerfile`: build-арги `PIP_INDEX_URL`/`PIP_RETRIES`/
    `PIP_TIMEOUT` — сборка в сетях, где pypi.org недоступен (9.7)
- [x] **Пуш**: завершён владельцем (28.11.2026) — `origin/main` = `3894527`
  (весь этап 3 в GitHub). Дальнейшие локальные коммиты пушить владельцу.
- [x] **Этап 4 — обогащение RAG типовыми вопросами** (план
  `plan/PLAN-ENRICH-RAG.md`, 28.11.2026):
  - [x] `widget_question.md` (корень, файл владельца) — канон 7 типовых Q&A;
    по решению владельца противоречащие факты заменены
  - [x] `knowledge/`: новый `orders.md` (заказ: форма на сайте/соцсети,
    **оплата при получении**); переписан `delivery.md` (самовывоз/СДЭК/Почта,
    **от 100 ₽** в зависимости от способа, формирование и отправка —
    **2 рабочих дня** + время службы; убрано устаревшее «от 390 ₽ /
    бесплатно от 2000 ₽ / в день заказа»); `honey.md`: явное «самый
    привычный — липовый» + разделы «Сколько стоит мёд?» / «Какой сорт
    мёда выбрать?»
  - [x] Тесты `tests/test_faq.py` (14): 7 вопросов → RAG top-1 = ожидаемый
    документ + фрагменты канонического ответа в LLM-контексте (реальный
    `knowledge/` + MockTransport, офлайн)
  - [x] `web/`: FAQ «Как заказать мёд?» + FAQ/бенефиты/процесс доставки →
    канон (от 100 ₽, 2 рабочих дня); чип «Как заказать мёд?» в
    `QUICK_QUESTIONS`; lint + build ✓
  - [x] `widget/`: `pytest` **44/44**; E2E docker: 7 вопросов через
    `:3000/widget/api/v1/chat` → 200, ответы по канону; readiness
    `docs_indexed: 14` (было 10)
  - [x] **Пуш**: завершён владельцем (28.11.2026) — `origin/main` =
    `15fd3e2` (весь этап 4 в GitHub)
- [x] **Этап 5 — MCP + сорта в БД + заказ через виджет** (план
  `plan/PLAN-MCP-ORDER.md`, 28.11.2026):
  - [x] `api/`: таблица `honeys` (миграция `0002_create_honeys`: схема +
    сид 4 сортов из `web/src/lib/content.ts`), `HoneyRepository` (+`upsert`),
    `GET /api/v1/honeys` (порядок `price_500 ASC`); `pytest` **13/13**
  - [x] `mcp/` — **отдельный модуль** (решение владельца): FastMCP
    streamable HTTP на `:8200/mcp` (инструменты `create_order`,
    `list_honeys` → REST `api/` через httpx); без БД и бизнес-логики
    (правило 4). MCP-app — **корневое** ASGI-приложение (mount под
    FastAPI не работает: lifespan не выполняется); `/health` и
    `/health/ready` (503 без api/) — в том же app. `pytest` **7/7**
  - [x] `widget/`: tool-calling (LLM → `create_order`/`list_honeys` через
    `McpOrderClient` → MCP; цикл ≤5 раундов, `ENABLE_TOOL_CALLING` —
    аварийный выключатель; промпт — секция заказа); `pytest` **53/53**
  - [x] `web/`: `fetchHoneys()` + select сортов в форме из
    `GET /api/v1/honeys` (fallback — `content.ts`); кнопка «Создать заказ»
    в `chat-widget.tsx` → сообщение «Хочу заказать мёд»; lint + build ✓
  - [x] compose/k8s: сервис `mcp` (+`MCP_PORT`), `widget` — `MCP_URL=
    http://mcp:8200/mcp`, mcp-манифесты; ингресс не меняется
  - [x] E2E: живой сценарий заказа через чат (28.11.2026): «Хочу заказать
    мёд» → LLM (Qwen3.8-27B) уточняет имя/телефон/сорт → tool_call
    `create_order` → MCP → `api/` → запись в `orders` (psql: Иван Петров,
    `+79161234567`, Липовый) → в чате номер заявки. MCP-смоук из контейнера
    (`tools/list`, `create_order` → id) ✓; widget→mcp connectivity ✓;
    регрессия: `POST /api/v1/orders` → 201, FAQ-чат → 200, лендинг → 200.
    Tool-calling у Qwen3.8-27B **работает** (сервер поддерживает) —
    деградация `ENABLE_TOOL_CALLING=false` не потребовалась
  - Пины: `mcp==1.20.0` + `pydantic==2.11.7` в `mcp/` и `widget/`
    (mcp 1.20.0 использует приватный pydantic-API, удалённый в 2.14)
- [x] **Адаптация под Qwen4** (07.12.2026): ротация ключа LLM-сервера
  (старый отклонялся 401), `.env` — `LLM_MODEL=qwen4` (единственная модель
  в `GET /models`), `LLM_TEMPERATURE=0.7`, `LLM_MAX_TOKENS=1024`
  (рекомендации Qwen: температура выше дефолта 0.2, запас токенов на
  случай reasoning); `compose.yaml` — passthrough `LLM_TEMPERATURE`/
  `LLM_MAX_TOKENS` в сервис widget (ранее эти переменные до контейнера
  не доходили); `compose.env.example` — шаблон дополнен. Tool-calling
  у qwen4 **работает** (смоук: tool_call `list_honeys` с аргументами `{}`).
  E2E docker: readiness `llm: true, docs_indexed: 15`; FAQ «500 г липового»
  → 550 ₽ (канон); заказ через чат (3 раунда) → `create_order` → запись
  в `orders` (`5f426276`, телефон нормализован в `+79161234567`);
  регрессия: лендинг 200, honeys 200, заявка через прокси 201.
  Ключи (старый и новый) в git не попадали (`git log --all -S`,
  `git ls-files`, `git check-ignore .env`). pytest widget 53/53.
- [ ] **Перед реальным запуском:** заменить плейсхолдеры (секция 7).
  `LLM_*` в `.env` уже заполнены (виджет отвечает через LLM — 28.11.2026)
- Стек в момент записи: **поднят** (`docker compose up -d`: web, api,
  widget, mcp, postgres — 5 сервисов; readiness виджета `llm: true`,
  `docs_indexed: 15`; mcp `:8200/health/ready` 200; `alembic current`
  = `0002`; образы api/mcp/widget/web пересобраны после этапа 5).
  Остановка: `docker compose down` (данные БД в volume `medovaya-sloboda_pgdata`).

История коммитов: `fe2933b` (init) → `93bfb63` (manual) → `30b6f68` (feat: landing) →
`e80db0d` (Frist prototype. Only Web.) → `63ccb6e` (docs: CONTEXT.md) →
`e13c0a1` (refactor: web/ монорепо, standalone, proxy) → `51a2d6c` (feat(api): FastAPI) →
`62f5693` (feat(deploy): compose + k8s) → `3bb830b` (docs: план этапа 2, доки) →
`a61d9c8` (docs: архив контекста #2) → `4b153d1` (feat(web): виджет) →
`09ce770` (feat(deploy): compose+k8s widget) → `e6fbad8` (feat(widget): модуль) →
`5fa7d76` (docs: этап 3) → `3918493` (fix(widget): Dockerfile pip/build-арги) →
`1200a02` (docs: E2E docker проверен) → `3894527` (docs: живой LLM, = origin/main) →
`094dc1a` (docs: архив контекста #3) → `77952ea` (docs: план этапа 4) →
`539a67e` (feat(widget): knowledge по канону) → `2fd0e88` (test(widget): типовые
вопросы) → `ca55c3d` (fix(web): канон доставки/оплаты) →
`15fd3e2` (docs: этап 4 контекст, = origin/main) → `402ed96`
(feat(api): honeys + миграция 0002) → `62e97d7` (feat(mcp): отдельный модуль)
→ `6d7e33e` (feat(widget): tool-calling + MCP-клиент) → `3672926`
(feat(web): honeys в форме + кнопка) → `2f5d19b` (feat(deploy): mcp) →
`2ce3d7c` (docs: этап 5) = HEAD.

## 3. Стек

| Технология | Версия | Где |
|---|---|---|
| Node.js | ≥ 20 (проверялось 26.13.1) | web |
| Next.js | 16.4.6 (Turbopack, PPR, `output: standalone`) | web |
| React | 19.3.0 | web |
| Tailwind CSS | 4.3.3 | web (токены `@theme` в globals.css) |
| Python | 3.12.10 (winget, в `.venv`) | api |
| FastAPI / uvicorn | 0.116.1 / 0.35.0 | api |
| SQLAlchemy / Alembic | 2.0.41 / 1.15.2 | api |
| psycopg | 3.2.9 (binary) | api |
| pydantic-settings | 2.10.1 | api, widget (ENV, DATABASE_URL / LLM_*, CORS_ORIGINS) |
| pytest / httpx | 8.4.1 / 0.28.1 | api, widget (тесты, `requirements-dev.txt`) |
| FastAPI / uvicorn (widget) | 0.116.1 / 0.35.0 | widget (пины = api, `widget/requirements.txt`) |
| PostgreSQL | 16-alpine (compose, volume `pgdata`) | compose |
| Docker Desktop | 24.0.2 | окружение |

Версии Python-зависимостей **зафиксированы** в `api/requirements.txt` и
`widget/requirements.txt` (по требованию плана). Новые зависимости —
только с согласованием.

## 4. Структура и роли файлов

```
compose.yaml           — стек: web + api + widget + postgres (healthcheck, depends_on)
compose.env.example    — шаблон .env (порты, пароли, LLM_* — пусто, заполнить в .env)
plan/PLAN.md           — план этапа 1 (лендинг) — ИСТОЧНИК ТРЕБОВАНИЙ
plan/PLAN-BACKEND.md   — план этапа 2 (бэкенд) — ИСТОЧНИК ТРЕБОВАНИЙ
plan/PLAN-WIDGET.md    — план этапа 3 (модуль консультации) — ИСТОЧНИК ТРЕБОВАНИЙ
plan/PLAN-ENRICH-RAG.md — план этапа 4 (обогащение RAG) — ИСТОЧНИК ТРЕБОВАНИЙ
widget_question.md     — файл владельца: канон 7 типовых Q&A (этап 4) — НЕ ТРОГАТЬ
plan.md                — файл владельца «Только фронт» — НЕ ТРОГАТЬ
LOCAL_DEV.md           — инструкция запуска (compose + локально), архитектура
CONTEXT.md             — ЭТОТ ФАЙЛ
README.md              — краткое описание
.gitattributes         — *.sh/Dockerfile → LF (CRLF ломает docker-entrypoint)
web/
  src/
    app/
      api/[...path]/route.ts — прокси /api/* → API_PROXY_TARGET (GET/POST/PUT/DELETE)
      widget/[...path]/route.ts — прокси /widget/* → WIDGET_PROXY_TARGET (виджет)
      layout.tsx             — metadata (title/OG/Twitter), шрифты, skip-link
      page.tsx               — секции + JSON-LD (Farm, Product, FAQPage) + <ChatWidget/>
      globals.css            — дизайн-токены «мёд» (@theme), hex-паттерн, анимации
      icon.svg, robots.ts    — favicon, robots.txt
    components/              — секции (Header…Footer), icons, illustrations, year.tsx,
                               chat-widget.tsx (виджет консультации, use client)
    lib/
      site.ts                — ВСЕ контакты — ЕДИНАЯ ТОЧКА ИЗМЕНЕНИЯ
      content.ts             — ВСЕ контентные данные (мёд, цены, отзывы, FAQ)
      api.ts                 — клиент: submitOrder() → /api/v1/orders;
                               sendChatMessage() → /widget/api/v1/chat
  next.config.ts             — output: standalone; БЕЗ rewrites (см. правило 6.7)
  Dockerfile                 — 3 стадии: deps → build → runner (standalone, nextjs:1001)
api/
  app/
    main.py                  — create_app(repository) — DI, app.state.repository
    api/v1/orders.py         — POST /api/v1/orders (201/422)
    models/order.py          — ORM: orders (UUID PK, created_at server_default now())
    schemas/order.py         — OrderCreate/OrderRead + normalize_phone()
    storage/base.py          — OrderRepository (Protocol) — контракт для тестов
    storage/sqlalchemy.py    — SqlAlchemyOrderRepository (create/ping)
    health.py                — /health (liveness), /health/ready (readiness)
    config.py                — Settings: ENV, DATABASE_URL, CORS_ORIGINS, LOG_LEVEL
  alembic/ + alembic.ini     — миграции; 0001_create_orders; URL из DATABASE_URL
  tests/                     — conftest (SQLite in-memory, StaticPool), test_orders.py
  Dockerfile                 — python:3.12-slim, non-root (1000), entrypoint
  docker-entrypoint.sh       — alembic upgrade head → uvicorn (LF-only!)
widget/                      — модуль консультации (отдельный бэкенд, без БД)
  app/
    main.py                  — create_app(settings, llm, kb) — DI
    chat/                    — schemas (ChatRequest/Reply), prompts, LlmClient
                               (OpenAI-совместимый, httpx), ChatService (RAG→LLM),
                               router (POST /chat → 200/422/502/503)
    rag/                     — chunking, loader (knowledge/*.md), embedder
                               (LlmEmbedder + NgramHashEmbedder-fallback), store
                               (InMemoryKnowledgeStore, косинус), base (Protocol)
    health.py                — /health, /health/ready (llm up/down, docs_indexed)
    config.py                — Settings: LLM_BASE_URL, LLM_MODEL, LLM_API_KEY, …
  knowledge/                 — база знаний RAG: honey/faq/delivery/orders/contacts (.md)
  tests/                     — pytest 44: MockTransport LLM/эмбеддингов, без сети;
                               test_faq — типовые вопросы (канон widget_question.md)
  Dockerfile                 — python:3.12-slim, non-root (1000), uvicorn
deploy/k8s/                  — namespace, web-deployment/service,
                               api-deployment/service, api-hpa (1–5, CPU 70%),
                               api-configmap, api-secret.example,
                               widget-deployment/service/configmap/secret.example,
                               ingress (/api → api, /widget → widget, / → web)
```

## 5. Как работать (быстрый старт)

```bash
# основной способ — всё в Docker (LLM_* — из .env; см. «Первый запуск виджета»
# в LOCAL_DEV.md):
docker compose up --build        # web :3000, api :8000, widget :8100 (docs), postgres
docker compose down              # остановить (данные БД сохраняются)

# фронт (локально, без Docker):
cd web
npm install && npm run dev       # hot reload → http://localhost:3000
npm run lint && npm run build    # проверки

# бэк (локально, без Docker):
cd api
python -m venv .venv && .venv\Scripts\activate    # Windows (Linux: source .venv/bin/activate)
pip install -r requirements-dev.txt
uvicorn app.main:app --reload    # → http://localhost:8000
pytest                           # 9 тестов, без инфраструктуры

# консультация (локально, без Docker; LLM_* — из .env в корне или env):
cd widget
python -m venv .venv && .venv\Scripts\activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload    # → http://localhost:8100
pytest                           # 44 теста (вкл. типовые вопросы), без инфраструктуры
```

E2E-проверка (задача плана): `curl -X POST http://localhost:3000/api/v1/orders
-H 'Content-Type: application/json' -d '{"name":"Тест","phone":"+7 900 123-45-67","honey":"Липовый"}'`
→ `201 {id, created_at}`; запись видна в psql:
`docker compose exec postgres psql -U medovaya -d medovaya -c 'SELECT * FROM orders;'`.

E2E-проверка консультации (после заполнения `LLM_*` в `.env`):
`curl -X POST http://localhost:3000/widget/api/v1/chat -H
'Content-Type: application/json' -d '{"message":"Сколько стоит липовый мёд?"}'`
→ `200 {reply, sources: [{title, excerpt, score}], model}`; без LLM — `503`
и баннер в UI (лендинг при этом работает).

Подробности — `LOCAL_DEV.md`.

## 6. Правила проекта (соблюдать в каждой сессии)

1. **Монорепо:** фронт только в `web/`, бэк только в `api/`, манифесты только
   в `deploy/`. Не смешивать слои и не поднимать файлы на корень без решения.
2. **Фронт:** контакты — только `web/src/lib/site.ts`; контент — только
   `web/src/lib/content.ts`; не хардкодить данные в компонентах.
   Цвета — только токены `@theme` (`honey-*`, `bark-*`, `cream`).
3. **Доступность/SEO/мобайл** (наследие этапа 1): семантика, один H1,
   aria-атрибуты интерактива, `focus-visible`, `prefers-reduced-motion`,
   mobile-first (360px → 1440px). JSON-LD в `page.tsx` синхронизировать
   с контентом.
4. **API:** эндпоинты — только в `/api/v1/*` (версионирование). Логика
   хранилища — за контрактом `OrderRepository` (`app/storage/base.py`);
   API-слой работает через DI (`get_repository`). Не создавать запросов к БД
   мимо репозитория.
5. **Валидация/нормализация** — в `app/schemas/order.py` (pydantic),
   не в роутерах. Нормализация телефона — `normalize_phone()`.
6. **Миграции:** каждое изменение схемы — новый Alembic-ревиз
   (`alembic revision --autogenerate -m "…"`, прогнать руками до коммита).
   В Docker `alembic upgrade head` идёт в entrypoint; в Kubernetes — один
   раз вручную ДО скейла (HPA) — иначе конкуренция за `schema_migrations`.
7. **Прокси web → api:** НЕ вводить `rewrites` в `next.config.ts` —
   они «зашиваются» в `.next/routes-manifest.json` на этапе `next build`
   и не подхватывают `API_PROXY_TARGET` рантайма (ошибка 500 в Docker).
   Единая точка проксирования — `web/src/app/api/[...path]/route.ts`.
8. **Next.js 16 (PPR):** `new Date()` и прочие нестабильные значения
   запрещены в серверных компонентах SSG; каноничный приём —
   `useSyncExternalStore` (пример: `web/src/components/year.tsx`).
   `output: standalone` в `web/next.config.ts` — НУЖЕН для Docker/k8s, не вычищать.
9. **Коммиты:** conventional style (`feat:`, `fix:`, `docs:`, `chore:`,
   `refactor:`), осмысленные сообщения. Пуш из этой среды НЕ работает (9.1) —
   коммитить локально, пуш — владельцу.
10. **Проверять результат:** web — `npm run lint` + `npm run build`;
    api — `pytest`; после интеграционных изменений — `docker compose up -d --build`
    + E2E curl + psql.

## 7. Чек-лист перед релизом (плейсхолдеры)

- [ ] `web/src/lib/site.ts`: телефон `+7 (900) 000-00-00`, WhatsApp, Telegram,
      e-mail, адрес, часы
- [ ] `web/src/app/layout.tsx`: `metadataBase` → реальный домен
- [ ] `web/src/app/page.tsx`: URL в JSON-LD (`@id`, address)
- [ ] `web/src/lib/content.ts`: цены 4 сортов (420–1050 ₽ — выдуманы), отзывы
- [ ] `web/src/components/illustrations.tsx`: SVG → реальные фото
- [ ] `compose.env.example` → `.env`: пароль БД для прода (не дефолтный!)
- [ ] `deploy/k8s/`: образы `registry.example.com/medovaya/*` → реальный
      registry; домен `shop.example.com` в ingress; `api-secret` (DATABASE_URL)
      и `widget-secret` (LLM_*) создать отдельно; `CORS_ORIGINS` → реальный
      домен (configmap)
- [ ] `.env` (корень): `LLM_BASE_URL`/`LLM_MODEL`/`LLM_API_KEY` — строка
      подключения к локальной LLM (не попадает в git)
- [ ] `widget/knowledge/*.md` — сверить с реальным ассортиментом/ценами
      (канон Q&A — `widget_question.md`; `web/src/lib/content.ts`
      синхронизирован с тем же каноном)

## 8. Ключевые решения (почему так)

- **Монорепо web/ + api/** — решение владельца (этап 2): один репозиторий,
  отдельные каталоги; перенос через `git mv` с сохранением истории.
- **Прокси через route handler, а не rewrites** — реwrites статичны
  (build time), route handler читает `API_PROXY_TARGET` на каждый запрос —
  один и тот же образ работает в dev/compose/k8s.
- **Один origin для браузера** (web проксирует /api) — нет CORS в браузере,
  единая точка входа; в k8s это закрывает ingress-правило `/api` → api.
- **DI через create_app(repository)** — приложение не знает конкретную БД;
  тесты — SQLite in-memory (+StaticPool) без инфраструктуры.
- **`output: standalone`** — компактный артефакт Node-сервера для
  Docker/k8s (standalone + static + public).
- **Postgres в compose: volume `pgdata`** — данные переживают `down`
  (без `-v`). В k8s PostgreSQL внешний (managed или отдельный релиз) —
  в `api-secret`.
- **Аутентификации/лимитов пока нет** — заявка публична (этап 1 бэкенда).
  Следующие шаги: rate-limit/CAPTCHA, метрики и алерты.
- **Закреплённые версии Python** — воспроизводимость (требование плана).
- **`widget/` — отдельный бэкенд** (требование этапа 3): свой образ/порт/
  тесты, никакого общего кода с `api/`; сбой LLM не роняет приём заявок.
- **`httpx` вместо openai/langchain-SDK** в `widget/`: 4 лёгкие зависимости,
  полный контроль над OpenAI-совместимыми вызовами, мок в тестах.
- **RAG без БД и с fallback-эмбеддером**: знания — статичные `knowledge/*.md`
  (индекс в памяти при старте); если сервер LLM без `/embeddings` —
  `NgramHashEmbedder` (детерминированно, офлайн). Chat-only-серверы
  (vLLM/LM Studio) не «убивают» виджет.
- **Диалоги не логируются** (MVP): история — в клиенте (окно ≤6). Кандидат
  в этап 5: логирование диалогов/аналитика + SSE-стриминг.
- **Контент RAG и лендинга — один канон** (решение владельца, этап 4):
  ответы в `widget_question.md` авторитетны; противоречащие факты
  («от 390 ₽ / бесплатно от 2000 ₽ / в день заказа») заменены в
  `widget/knowledge/` и `web/src/lib/content.ts`. Обновление условий —
  сначала канон, затем KB и лендинг (защита: `tests/test_faq.py`).
- **`mcp/` — отдельный модуль** (решение владельца, этап 5): MCP-адаптер
  «MCP ⇄ REST» (FastMCP streamable HTTP, :8200, без БД) — валидация,
  каталог и записи — только в `api/`; изоляция сбоев/жизненных циклов.
  MCP-app — корневое ASGI-приложение: `streamable_http_app()` FastMCP
  требует выполнения lifespan (task-group session manager), под
  `app.mount()` lifespan не вызывается — проверено по SDK 1.20.0.
  `/health*` добавляются в тот же Starlette-app.
- **Сорта мёда — таблица `honeys` в БД** (этап 5): сид — миграция
  `0002` (данные из `content.ts`); источник цен/сортов для заказов
  (форма лендинга через `GET /api/v1/honeys`, чат через MCP
  `list_honeys`). `content.ts` остаётся витриной SSG (при `next build`
  api-контейнера нет) и fallback'ом формы. Смена цен/сортов: новая
  дата-миграция + правка `content.ts` + сверка `widget/knowledge/honey.md`.
- **Пины `mcp==1.20.0` + `pydantic==2.11.7`** (в `mcp/` и `widget/`):
  mcp 1.20.0 использует `pydantic._internal...eval_type_backport` —
  приватный API, удалённый в pydantic 2.14; без пина Docker-сборка
  подтягивает свежий pydantic → ImportError при старте.

## 9. Известные проблемы

1. **SSH-пуш из среды агента падает:** `git@github.com: Permission denied
   (publickey)`. Ключ `~/.ssh/id_rsa.pub` (SHA256:`p3Cj+I7Kva9O73ZemWLO0Iyj5Jyf1lj2V8K7gtw4eC4`)
   GitHub не принимает; владелец пушит из своей среды успешно.
   **Действие агента:** коммитить локально, не ретраить пуш, сообщать владельцу.
2. **Google Fonts при сборке** требует сети до fonts.gstatic.com.
3. **Windows + bash-скрипты:** редакторы/PowerShell пишут CRLF; CRLF в
   shebang ломает `docker-entrypoint.sh` (`/bin/sh\r: no such file`).
   Защита: `.gitattributes` (LF для *.sh/Dockerfile) + `Format-Hex` после
   ручных правок.
4. **kubectl без кластера** в этой среде — манифесты `deploy/k8s/` валидированы
   синтаксически (YAML), но НЕ кластером.
5. **PowerShell + curl/JSON:** экранирование кавычек ломает JSON —
   гонять тело запроса из файла (`--data @file.json`).
6. `plan.md` — файл владельца (НЕ редактировать). `README.md`/`LOCAL_DEV.md`/
   `CONTEXT.md`/`plan/PLAN*.md` — ведёт агент по поручению.
7. **pypi.org недоступен в этой сети** (TCP-коннект есть, но HTTPS-риды/
   TLS-хендшейк таймаутят; npm/зеркала PyPI работают). Сборка `widget`
   (pip) падает ~100 c на 5 ретраях. **Обход:** `docker compose build
   --build-arg PIP_INDEX_URL=https://mirrors.aliyun.com/pypi/simple widget`
   (build-арг уже в `widget/Dockerfile`; дефолт — pypi.org). Хостовый pip
   (`api/.venv`) при этом работает нестабильно — не полагаться.
8. **Хостовая сеть не видит LLM-сервер** (curl с хоста: HTTP 000/таймаут;
   из контейнеров виджет-сете — виден). **Обход:** проверки LLM (в т.ч.
   `GET /models` — «как узнать имя модели» в LOCAL_DEV.md) гонять из
   контейнера: `docker cp <скрипт> medovaya-sloboda-widget-1:/tmp/ &&
   docker compose exec -T widget python /tmp/<скрипт>`.

## 10. Ссылки

- План этапа 1: `plan/PLAN.md`; план этапа 2: `plan/PLAN-BACKEND.md`
- Локальный запуск и архитектура: `LOCAL_DEV.md`
- Документация Next.js 16: https://nextjs.org/docs (обращать внимание на PPR)
- Документация FastAPI: https://fastapi.tiangolo.com

## 11. Журнал изменений (changelog)

| Дата | Событие | Коммиты |
|---|---|---|
| 27.11.2026 | Этап 1: лендинг (10/10 шагов плана), SSG/SEO/а11y | `30b6f68`, `e80db0d` |
| 27.11.2026 | Архив контекста #1 (CONTEXT.md) | `63ccb6e` |
| 27.11.2026 | Этап 2: монорепо `web/`+`api/`; FastAPI `POST /api/v1/orders` + нормализация телефона; SQLAlchemy+Alembic; pytest 9/9; Dockerfile'ы; compose (web+api+pg); k8s (HPA 1–5, ingress); **E2E проверен** (201 через web-прокси, запись в Postgres). Найденные и устранённые дефекты: rewrites в билд (заменил на route handler), CRLF в entrypoint (→ LF + .gitattributes) | `e13c0a1`, `51a2d6c`, `62f5693`, `3bb830b` |
| 27.11.2026 | Архив контекста #2: состояние зафиксировано (HEAD `3bb830b`, дерево чистое, стек остановлен, данные БД в volume pgdata, пуш ждёт владельца); исправлена строка «История коммитов» | `a61d9c8` |
| 27.11.2026 | Этап 3: модуль консультации — `widget/` (FastAPI, RAG `knowledge/*.md` + fallback-эмбеддер, OpenAI-совместимый LLM-клиент на httpx, OpenAPI/Swagger, pytest 30/30), виджет-UI в `web/` (`chat-widget.tsx`, `sendChatMessage`, прокси `/widget/*`), compose +k8s (сервис `widget`, `LLM_*` из `.env`, ingress `/widget`). **E2E через docker проверен**: стек поднят, `/health/ready` 503 `{llm:false, docs_indexed:10}`, `POST :3000/widget/api/v1/chat` → 503-баннер (LLM не подключён), регрессия `orders` → 201. Найденные и устранённые дефекты: pypi.org недоступен в сети среды (→ build-арг `PIP_INDEX_URL` в `widget/Dockerfile`, сборка через зеркало), устаревший образ web не имел прокси `/widget` (→ rebuild) | `4b153d1`, `09ce770`, `e6fbad8`, `5fa7d76`, `3918493` |
| 28.11.2026 | Подключён живой LLM к виджету: заполнен `.env` (модель `Qwen3.8-27B` — единственная, доступная под ключом; список получен через `GET /models` из контейнера виджета), убраны пробелы после `=`; живая E2E: `/health/ready` `200 llm:true`, вопрос о цене липового мёда → `200` с верной ценой (550 ₽) и RAG-источниками (~4 c). В `.gitignore` убрана избыточная строка `widget/.env` (корневой паттерн `.env` уже покрывает любой уровень). Проверено: ни `.env`, ни ключ, ни домен LLM в коммитах/истории не были (`git log --all -S`, `git ls-files`) | конфиг в `.env` — вне git; доки: `1200a02`, `3894527` |
| 28.11.2026 | Архив контекста #3: состояние зафиксировано (HEAD `3894527` = `origin/main` — **пуш завершён**, дерево чистое, стек поднят: web/api/widget/postgres, readiness виджета `llm: true`; данные БД в volume `medovaya-sloboda_pgdata`) | `094dc1a` |
| 28.11.2026 | Этап 4: обогащение RAG типовыми вопросами (`widget_question.md` — канон, решение владельца): `knowledge/` — новый `orders.md` (заказ + оплата при получении), `delivery.md` по канону (самовывоз/СДЭК/Почта, от 100 ₽, 2 рабочих дня + служба; убраны «390 ₽ / бесплатно от 2000 ₽ / в день заказа»), `honey.md` — «самый привычный — липовый» + разделы цены/выбор сорта. Тесты `test_faq.py` (14, против реального `knowledge/`): RAG top-1 + фрагменты канонических ответов в LLM-контексте; `pytest` 44/44. Фронт: FAQ «Как заказать мёд?», доставка/оплата → канон (FAQ/бенефиты/процесс), чип в виджете; lint+build ✓. **E2E docker**: 7 вопросов через `:3000/widget/api/v1/chat` → 200, ответы совпадают с каноном, readiness `docs_indexed: 14`. Найденные и устранённые дефекты: фрагменты ответов вытеснялись из вырезок 256 символов (→ сокращены первые секции `orders.md`/`delivery.md`), хэш-коллизии fallback-эмбеддера на «почему мёд густеет» (→ каноническая формулировка «мёд густеет, потому что кристаллизуется» в чанке у заголовка) | `77952ea`, `539a67e`, `2fd0e88`, `ca55c3d` |
| 28.11.2026 | Архив контекста #4: состояние зафиксировано (HEAD `15fd3e2` = `origin/main` — **пуш этапа 4 завершён владельцем**, дерево чистое, стек поднят: web/api/widget/postgres — все Up, readiness виджета `llm: true, docs_indexed: 14`; образы web/widget пересобраны после этапа 4; данные БД в volume `medovaya-sloboda_pgdata`) | текущий коммит |
| 28.11.2026 | Этап 5 (план `plan/PLAN-MCP-ORDER.md`): `api/` — таблица `honeys` (миграция `0002`: схема + сид 4 сортов из `content.ts`), `HoneyRepository` (+`upsert`), `GET /api/v1/honeys` (порядок price_500 ASC), pytest 13/13. `mcp/` — новый отдельный модуль (решение владельца): FastMCP streamable HTTP :8200/mcp, инструменты `create_order`/`list_honeys` → REST api/ (адаптер без БД); MCP-app — корневое ASGI-приложение (mount не работает: lifespan SDK не запускается); pytest 7/7 (реальный MCP-клиент, ASGITransport). `widget/` — tool-calling (LLM → `McpOrderClient` → MCP; цикл ≤5, `ENABLE_TOOL_CALLING`), pytest 53/53. `web/` — `fetchHoneys()`, select сортов в форме из endpoint (fallback `content.ts`), кнопка «Создать заказ» в виджете; lint+build ✓. compose/k8s — сервис `mcp` (`MCP_PORT`), `MCP_URL` у widget, mcp-манифесты (ингресс без изменений). Пины `mcp==1.20.0` + `pydantic==2.11.7` (приватный pydantic-API mcp 1.20.0 удалён в 2.14). Дефекты, найденные и устранённые: pip-«зависание» (ключ: `--disable-pip-version-check` — version-check идёт на недоступный pypi.org), starlette-бум (mcp тянет starlette 1.x, несовместимый с fastapi 0.116 → `starlette<0.48`/существующие 0.47.3) | 402ed96, 62e97d7, 6d7e33e, 3672926, 2f5d19b, 2ce3d7c |
| 07.12.2026 | Адаптация виджета под Qwen4: ротация ключа LLM-сервера (старый → 401), `LLM_MODEL=qwen4` (точный id из `GET /models`), `LLM_TEMPERATURE=0.7` + `LLM_MAX_TOKENS=1024` в `.env`; `compose.yaml` — passthrough этих переменных в widget (ранее не прокидывались), `compose.env.example` — шаблон. Tool-calling qwen4 проверен смоуком (tool_call `list_honeys`). E2E docker: readiness `llm:true, docs_indexed:15`, FAQ-цена 550 ₽ верна, заказ через чат (3 раунда) → `orders` (телефон нормализован), лендинг/honeys/заявка-через-прокси — 200/200/201. Секреты в git не попадали (`git log --all -S` по обоим ключам, `git ls-files`, `git check-ignore`) | локально (не закоммичено) |

