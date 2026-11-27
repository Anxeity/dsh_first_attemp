# CONTEXT — контекст проекта для будущих сессий

> **Назначение файла:** единая точка входа для AI-агента или разработчика,
> возвращающегося к проекту. Прочитать этот файл ДО начала работы.
> Дата актуальности: 27.11.2026 (после этапа 2 — бэкенд).
> Перед работой перечитать секцию 2 и `git log --oneline`.

## 1. Что это за проект

Монорепо **«Медовая слобода»**: одностраничный лендинг для продажи мёда
с собственной пасеки (русский, mobile-first) + бэкенд приёма заявок.

- **`web/`** — Next.js 16 (SSG, `output: standalone`). Форма заявок
  отправляет `POST /api/v1/orders` через route handler-прокси.
- **`api/`** — FastAPI: приём заявок → PostgreSQL (таблица `orders`).
- **`compose.yaml`** — локальный запуск одним стекком;
  **`deploy/k8s/`** — манифесты Kubernetes (HPA, ingress).
- **Remote:** `git@github.com:Anxeity/dsh_first_attemp.git` (ветка `main`).

## 2. Текущее состояние (27.11.2026)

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
- [ ] **Пуш**: коммиты локальные; пуш — владелец (SSH из среды агента не работает, 9.1).
  Локальный `main` на 4 коммита впереди `origin/main` (e13c0a1…3bb830b).
- [ ] **Перед реальным запуском:** заменить плейсхолдеры (секция 7)
- Стек в момент записи (после E2E-проверки): **остановлен** (`docker compose down`);
  данные БД сохранены в volume `medovaya-sloboda_pgdata`.
  Восстановление: `docker compose up -d` (web :3000, api :8000, postgres :5432).

История коммитов: `fe2933b` (init) → `93bfb63` (manual) → `30b6f68` (feat: landing) →
`e80db0d` (Frist prototype. Only Web.) → `63ccb6e` (docs: CONTEXT.md) →
`e13c0a1` (refactor: web/ монорепо, standalone, proxy) → `51a2d6c` (feat(api): FastAPI) →
`62f5693` (feat(deploy): compose + k8s) → `3bb830b` (docs: план этапа 2, доки) = HEAD.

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
| pydantic-settings | 2.10.1 | api (ENV, DATABASE_URL, CORS_ORIGINS) |
| pytest / httpx | 8.4.1 / 0.28.1 | api (тесты, `requirements-dev.txt`) |
| PostgreSQL | 16-alpine (compose, volume `pgdata`) | compose |
| Docker Desktop | 24.0.2 | окружение |

Версии Python-зависимостей **зафиксированы** в `api/requirements.txt`
(по требованию плана). Новые зависимости — только с согласованием.

## 4. Структура и роли файлов

```
compose.yaml           — стек: web + api + postgres (healthcheck, depends_on)
compose.env.example    — шаблон .env (WEB_PORT/API_PORT/PG_PORT, пароли)
plan/PLAN.md           — план этапа 1 (лендинг) — ИСТОЧНИК ТРЕБОВАНИЙ
plan/PLAN-BACKEND.md   — план этапа 2 (бэкенд) — ИСТОЧНИК ТРЕБОВАНИЙ
plan.md                — файл владельца «Только фронт» — НЕ ТРОГАТЬ
LOCAL_DEV.md           — инструкция запуска (compose + локально), архитектура
CONTEXT.md             — ЭТОТ ФАЙЛ
README.md              — краткое описание
.gitattributes         — *.sh/Dockerfile → LF (CRLF ломает docker-entrypoint)
web/
  src/
    app/
      api/[...path]/route.ts — прокси /api/* → API_PROXY_TARGET (GET/POST/PUT/DELETE)
      layout.tsx             — metadata (title/OG/Twitter), шрифты, skip-link
      page.tsx               — секции + JSON-LD (Farm, Product, FAQPage)
      globals.css            — дизайн-токены «мёд» (@theme), hex-паттерн, анимации
      icon.svg, robots.ts    — favicon, robots.txt
    components/              — секции (Header…Footer), icons, illustrations, year.tsx
    lib/
      site.ts                — ВСЕ контакты — ЕДИНАЯ ТОЧКА ИЗМЕНЕНИЯ
      content.ts             — ВСЕ контентные данные (мёд, цены, отзывы, FAQ)
      api.ts                 — клиент: submitOrder() → POST /api/v1/orders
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
deploy/k8s/                  — namespace, web-deployment/service,
                               api-deployment/service, api-hpa (1–5, CPU 70%),
                               api-configmap, api-secret.example, ingress
```

## 5. Как работать (быстрый старт)

```bash
# основной способ — всё в Docker:
docker compose up --build        # web :3000, api :8000 (docs), postgres :5432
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
```

E2E-проверка (задача плана): `curl -X POST http://localhost:3000/api/v1/orders
-H 'Content-Type: application/json' -d '{"name":"Тест","phone":"+7 900 123-45-67","honey":"Липовый"}'`
→ `201 {id, created_at}`; запись видна в psql:
`docker compose exec postgres psql -U medovaya -d medovaya -c 'SELECT * FROM orders;'`.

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
      создать отдельно; `CORS_ORIGINS` → реальный домен (configmap)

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
| 27.11.2026 | Архив контекста #2: состояние зафиксировано (HEAD `3bb830b`, дерево чистое, стек остановлен, данные БД в volume pgdata, пуш ждёт владельца); исправлена строка «История коммитов» | текущий |

