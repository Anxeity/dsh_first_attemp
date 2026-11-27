# План этапа 3: модуль консультации клиентов — виджет + отдельный RAG-бэкенд

> **Статус:** в работе (27.11.2026).
> **Решения владельца:** бэкенд виджета — отдельный модуль `widget/` (не в `api/`);
> виджет-UI — внутри основной вебки `web/`; RAG — собственный (индекс в памяти,
> база знаний — Markdown); LLM — локальный OpenAI-совместимый сервер (vLLM /
> LM Studio / llama.cpp), строка подключения и модель — в конфиге/`.env`;
> всё — в общий `docker compose`.
> **Предыдущий этап:** `plan/PLAN-BACKEND.md` (этап 2).

## 1. Архитектура

```
Браузер (лендинг)
  │  POST /widget/api/v1/chat  (тот же origin → CORS в браузере не нужен)
  ▼
web (Next.js) — route handler web/src/app/widget/[...path]/route.ts
  │  WIDGET_PROXY_TARGET (compose: http://widget:8100)
  ▼
widget/ (FastAPI, отдельный модуль и образ Docker)
  │  RAG: knowledge/*.md → чанки → векторы → top-k (косинус)
  │  генерация: POST {LLM_BASE_URL}/chat/completions (OpenAI-совместимый протокол)
  ▼
локальный OpenAI-совместимый LLM-сервер (URL/модель/ключ — в .env)
```

- **Отдельный модуль:** `widget/` самодостаточен (свой `app/`, `requirements*.txt`,
  `Dockerfile`, `tests/`), не импортирует код `api/` и наоборот.
- **Одна точка входа:** браузер ходит только в web; web проксирует `/widget/*`
  в сервис `widget` (паттерн этапа 2: route handler читает `WIDGET_PROXY_TARGET`
  в рантайме — НЕ rewrites, правило 6.7 CONTEXT.md).
- **OpenAPI:** `POST /api/v1/chat` имеет response_model и описания →
  `/openapi.json` (OpenAPI 3.1) + Swagger UI `/docs` у самого виджета.
- **Подключение к LLM** — только через OpenAI-совместимые эндпоинты
  (`/chat/completions`, `/embeddings`) на `httpx` (без тяжёлых SDK);
  URL/модель/ключ/таймаут — в `widget/app/config.py` (pydantic-settings),
  значения подаются переменными окружения из `.env`/compose.

## 2. Структура модуля

```
widget/
  Dockerfile                — python:3.12-slim, non-root (1000), uvicorn :8100
  .dockerignore
  requirements.txt          — зафиксированные пины (fastapi, uvicorn, httpx, pydantic-settings)
  requirements-dev.txt      — + pytest
  knowledge/                — база знаний RAG (Markdown, контент из web/src/lib/content.ts и site.ts)
    honey.md                — 4 сорта: описание, происхождение, цены 500 г / 1 кг
    faq.md                  — вопросы/ответы (натуральность, кристаллизация, хранение)
    delivery.md             — доставка, оплата, розница, скидки
    contacts.md             — телефон/WhatsApp/Telegram/e-mail/адрес/часы
  app/
    main.py                 — create_app(settings, llm, kb) — фабрика с DI (паттерн api/)
    config.py               — Settings: LLM_BASE_URL, LLM_MODEL, LLM_API_KEY, LLM_TIMEOUT,
                              LLM_MAX_TOKENS, LLM_TEMPERATURE, EMBEDDING_MODEL, RAG_TOP_K,
                              ENV, LOG_LEVEL, CORS_ORIGINS, KNOWLEDGE_DIR
    deps.py                 — DI: get_chat_service (из app.state)
    health.py               — GET /health (liveness), GET /health/ready (LLM up? docs>0?)
    rag/
      base.py               — Embedder (Protocol), Source (dataclass), KnowledgeBase (Protocol)
      chunking.py           — chunk_text: абзацы/предложения, ~400 симв., перекрытие 60
      embedder.py           — NgramHashEmbedder (локальный fallback, 3-граммы → dim 256)
                              + LlmEmbedder (POST {base}/embeddings, OpenAI-совместимый)
      store.py              — InMemoryKnowledgeStore: индекс в памяти, косинус, top-k
      loader.py             — load_knowledge(dir): *.md → Document(title=первый заголовок)
    chat/
      prompts.py            — системный промпт «консультант пасеки» + сборка сообщений
      schemas.py            — ChatRequest / ChatHistoryMessage / ChatReply / ChatSource
      service.py            — ChatService: search → контекст → LLM → ChatReply
      router.py             — POST /api/v1/chat (200/422/502/503)
  tests/                    — pytest: LLM/эмбеддинги — httpx.MockTransport, DI в create_app
    conftest.py             — фикстуры: settings, knowledge_dir, kb, llm-транспорт, client
    test_chat.py            — 200+sources, 422 (message/history), 502/503
    test_rag.py             — чанкинг, индекс/top-k, fallback-эмбеддер, LlmEmbedder
    test_health.py          — liveness/readiness, /openapi.json + /docs
```

## 3. API-контракт виджета

| Метод | Путь (в сервисе widget) | Результат |
|---|---|---|
| POST | `/api/v1/chat` | `200 {reply, sources: [{title, excerpt, score}], model}` · `422` (Pydantic) · `502` (LLM отклонил запрос) · `503` (LLM недостижим) |
| GET | `/health` | `{"status":"ok"}` (liveness) |
| GET | `/health/ready` | `200 {"status":"ok","llm":true,"docs_indexed":N}` / `503 {"status":"degraded",...}` |
| GET | `/openapi.json`, `/docs` | OpenAPI 3.1 (генерирует FastAPI) |

Body `POST /api/v1/chat`:
```json
{
  "message": "Какой мёд выбрать детям?",
  "history": [{ "role": "user", "content": "…" }, { "role": "assistant", "content": "…" }]
}
```
- `message` — 1…500 символов (после trim);
- `history` — опционально, `role: user|assistant`, `content` ≤ 2000,
  не более 12 последних сообщений (лишние отбрасываются на валидации);
- **Без БД**: диалог хранит клиент и шлёт окном (MVP; логирование диалогов — этап 4).

## 4. Конфиг (строка подключения к LLM — в конфиге)

| Переменная | Назначение | Дефолт |
|---|---|---|
| `LLM_BASE_URL` | строка подключения к LLM (OpenAI-совместимый корень, напр. `http://host:8000/v1`) | `http://host.docker.internal:11434/v1` |
| `LLM_MODEL` | имя модели на сервере | `llama3.1` |
| `LLM_API_KEY` | ключ (если сервер требует auth) | пусто |
| `LLM_TIMEOUT` | таймаут запроса, с | 60 |
| `LLM_MAX_TOKENS` | лимит ответа | 512 |
| `LLM_TEMPERATURE` | температура | 0.2 |
| `EMBEDDING_MODEL` | модель эмбеддингов; **пусто → локальный fallback-эмбеддер** | пусто |
| `RAG_TOP_K` | чанков контекста | 3 |
| `KNOWLEDGE_DIR` | папка с .md (в Docker — `knowledge`) | `knowledge` |
| `ENV`, `LOG_LEVEL`, `CORS_ORIGINS` | как в `api/` | dev/INFO/* |

**RAG-эмбеддинги (fallback):** при старте пробуем `POST {LLM_BASE_URL}/embeddings`
на пробном тексте. Если сервер отвечает ошибкой (у chat-only vLLM/LM Studio
эндпоинта нет) — warning в лог и переход на `NgramHashEmbedder` (чистый Python,
md5 3-грамм → вектор dim 256, L2-норма, детерминированно, офлайн). Виджет
работает в любом случае; «честные» эмбеддинги — когда в `EMBEDDING_MODEL`
укажете модель на сервере (одна переменная, без кода).

## 5. Виджет во фронтенде (`web/`)

- `src/components/chat-widget.tsx` — `use client`, плавающая кнопка
  (справа-снизу, `IconChat`), панель-чат: приветствие ассистента, 3 быстрых
  вопроса-чипа, typing-индикатор, история в state (окно ≤ 6), `role="log"` +
  `aria-live`, Esc, focus management, `prefers-reduced-motion`.
- `src/lib/api.ts` — `sendChatMessage(message, history)` →
  `POST /widget/api/v1/chat`, типы `ChatHistoryMessage/ChatSource/ChatReply`,
  тот же стиль `ApiError`.
- `src/app/widget/[...path]/route.ts` — прокси `/widget/* → WIDGET_PROXY_TARGET`
  (копия паттерна `api/[...path]/route.ts`, адрес — из `process.env` в рантайме).
- `page.tsx` — `<ChatWidget />` после `<Footer />` (fixed-позиционирование).
- Контакты в виджете — только из `lib/site.ts` (правило 2 CONTEXT.md).

## 6. Docker Compose и окружение

- `compose.yaml` — новый сервис `widget` (build `./widget`, порт
  `${WIDGET_PORT:-8100}:8100`, `extra_hosts: host.docker.internal:host-gateway`,
  env `LLM_BASE_URL/LLM_MODEL/LLM_API_KEY` из `.env` с дефолтами);
  `web`: `+WIDGET_PROXY_TARGET=http://widget:8100`, `depends_on: [api, widget]`.
- `compose.env.example` — `+LLM_BASE_URL, LLM_MODEL, LLM_API_KEY, WIDGET_PORT`
  (LLM_* — пустые, с `# TODO: заполнить в .env перед первым запуском`).
- Секретные значения — только в живом `.env` (корень); `.gitignore` уже
  игнорирует `.env`/`.env.*`, не игнорирует `!.env.example`.
- `deploy/k8s/` — `widget-deployment.yaml`, `widget-service.yaml`,
  `widget-configmap.yaml`, `widget-secret.example.yaml` (LLM_*),
  ingress: `+ /widget → widget`.

## 7. Шаги

| # | Шаг | Результат |
|---|-----|-----------|
| 0 | `plan/PLAN-WIDGET.md` | план зафиксирован |
| 1 | Каркас `widget/`: requirements (пины), `create_app`, `config.py`, `/health`, `/health/ready` | приложение поднимается |
| 2 | `knowledge/*.md` + RAG: chunking, индекс, `LlmEmbedder` + `NgramHashEmbedder` (fallback) | свой RAG |
| 3 | `ChatService` (RAG→промпт→LLM) + `POST /api/v1/chat` (200/422/502/503) | эндпоинт |
| 4 | OpenAPI: `/openapi.json` + `/docs` (тесты) | OpenAPI-совместимость |
| 5 | pytest c `MockTransport`: 200+sources, 422, health, fallback, 502/503 | зелёные тесты |
| 6 | Фронт: `chat-widget.tsx`, `sendChatMessage`, прокси `/widget/[...path]`, `page.tsx` | виджет на лендинге |
| 7 | `web`: `npm run lint` + `npm run build` | фронт ок |
| 8 | `compose.yaml` (+widget), `compose.env.example`, `widget/Dockerfile`, `.dockerignore`, k8s | стек одной командой |
| 9 | E2E: `docker compose up -d --build` → `curl POST http://localhost:3000/widget/api/v1/chat`; без LLM — корректный 503 + баннер в UI; с `LLM_BASE_URL` в `.env` — живой ответ | виджет отвечает |
| 10 | Доки: `CONTEXT.md`, `LOCAL_DEV.md`, `README.md`; коммиты `feat(widget):` / `feat(web):` / `feat(deploy):` / `docs:` | git (пуш — владельцу) |

## 8. DoD

- [ ] `widget/` — отдельный модуль: свои `app/`, `requirements*.txt`, `Dockerfile`, `tests/`; общего кода с `api/` нет
- [ ] `widget/`: `pytest` зелёный (без инфраструктуры: `MockTransport` + DI)
- [ ] `web/`: `npm run lint` + `npm run build` ✓
- [ ] `docker compose up --build` → web :3000 (виджет в углу), api :8000, widget :8100, postgres :5432
- [ ] `POST /widget/api/v1/chat` через web-прокси: 200 (с LLM) / 503 (без LLM); UI показывает «позвоните нам»
- [ ] `GET /health/ready` widget: `llm: up/down, docs_indexed: N > 0`
- [ ] `/openapi.json` — OpenAPI 3.1 с `POST /api/v1/chat` и response-models; `/docs` доступен
- [ ] `LLM_BASE_URL`/`LLM_MODEL`/`LLM_API_KEY` — только в конфиге/`.env`; `git check-ignore .env` ✓; в git секреты не попадают
- [ ] `CONTEXT.md` + `LOCAL_DEV.md` актуальны (раздел «Первый запуск виджета»)

## 9. Ключевые решения (почему так)

- **Отдельный `widget/`, а не router в `api/`** — решение владельца: изоляция
  сбоев (упал LLM — не падает приём заявок), отдельный образ/порт/жизненный цикл.
- **`httpx` вместо openai/langchain-SDK** — 4 лёгкие зависимости, закреплённые
  пины (требование проекта), полный контроль над OpenAI-совместимыми вызовами,
  простой мокинг в тестах.
- **Индекс в памяти, без новой БД** — знания статичные MD (~10 кБ), индексация
  при старте < 1 с; Postgres виджету не нужна.
- **Без SSE-стриминга в этапе 3** — MVP: один POST → полный ответ (локальная
  LLM отвечает медленно; стрим через прокси-слои усложнит без выгоды).
  Стриминг — кандидат в этап 4.
- **Fallback-эмбеддер** — chat-only vLLM/LM Studio не имеют `/embeddings`;
  без fallback виджет «умрёт» при старте. Детерминированно, офлайн, покрыто тестами.
- **Прокси `/widget/*` отдельным route handler** — единый паттерн проекта
  (правило 6.7), один origin → без CORS.
- **Порт 8100** — не конфликтует с api :8000 / web :3000 / pg :5432.
- **Секреты в живом `.env`** — `.gitignore` строки 31–34 уже покрывают
  (`.env`, `.env.*` игнорируются; `!.env.example` — шаблон без секретов).
  В Docker образ ключ не запекается (только `environment:` compose).

## 10. Риски

- **Скорость локальной LLM**: 5–30 с на ответ — typing-индикатор в UI,
  таймаут 60 с на сервере; стриминг отложен.
- **Качество RAG без embedding-модели**: n-граммы «грубее» векторов модели;
  с `EMBEDDING_MODEL` в `.env` качество вырастет без изменения кода.
- LLM-сервер должен быть виден из контейнеров на хосте (LAN/localhost-URL);
  дефолт `host.docker.internal` + `host-gateway` это закрывает в Docker.
- **E2E с живым LLM** — после заполнения `.env` владельцем (до этого шаг 9
  проверяет деградацию без LLM: 503 + баннер в UI).
