# План этапа 2: FastAPI-бэкенд + разделение моно-репо + Docker Compose + k8s

> **Статус:** ✅ **ВЫПОЛНЕНО** (27.11.2026). E2E проверен: `POST /api/v1/orders`
> через web-прокси → 201 → запись в PostgreSQL; pytest 9/9;
> `docker compose up --build` поднимает web :3000 / api :8000 / postgres :5432.
> **Отклонения от плана:** (1) прокси web→api реализован route handler'ом
> `web/src/app/api/[...path]/route.ts` вместо rewrites — rewrites «зашиваются»
> в build и не подхватывают `API_PROXY_TARGET` рантайма контейнера;
> (2) `adduser` в api/Dockerfile — `--ingroup` (Debian), не `--gid`.
> **Решения владельца:** PostgreSQL **в Docker** с первого дня; `docker compose` поднимает
> весь стек (web + api + pg); структура БД — через миграции (Alembic);
> k8s-готовность и масштабируемость — обязательны.
> **Предыдущий этап (лендинг):** `plan/PLAN.md`.

## 1. Целевая структура

```
web/                      — весь Next.js (git mv из корня, история git сохраняется)
  Dockerfile              — multi-stage, output: 'standalone'
  .dockerignore
  (package.json, next.config.ts, tsconfig.json, src/, public/, AGENTS.md …)
api/                      — FastAPI
  Dockerfile              — python:3.12-slim, nonroot
  .dockerignore
  docker-entrypoint.sh    — alembic upgrade head → uvicorn
  requirements.txt / requirements-dev.txt   — зафиксированные пины
  alembic.ini + alembic/  — env.py, script.py.mako, versions/0001_create_orders.py
  app/
    main.py               — create_app() фабрика, CORS, обработчики ошибок
    config.py             — pydantic-settings: ENV, DATABASE_URL, CORS_ORIGINS, LOG_LEVEL
    deps.py               — DI: get_repository (переопределяется в тестах)
    health.py             — GET /health (liveness), GET /health/ready (пинг БД)
    schemas/order.py      — OrderCreate / OrderRead (Pydantic v2), нормализация телефона
    models/order.py       — ORM orders
    storage/              — base.py (Protocol), sqlalchemy.py (реализация)
    api/v1/orders.py      — POST /api/v1/orders — единственный бизнес-эндпоинт
  tests/                  — pytest + httpx, SQLite in-memory через DI
compose.yaml              — postgres + api + web, healthcheck, volume pgdata
.env.example
deploy/k8s/               — namespace, api+web (deployment/service), HPA, configmap,
                            secret.example, ingress (/api/* → api, / → web)
.gitignore                — + Python-секция
plan/PLAN-BACKEND.md      — этот файл
CONTEXT.md / LOCAL_DEV.md — обновить (шаг 10)
```

## 2. БД и миграции

- **PostgreSQL 16** (`postgres:16-alpine`, healthcheck `pg_isready`, volume `pgdata`).
- **Таблица `orders`** (миграция `0001_create_orders`, upgrade/downgrade):
  `id UUID PK` · `name VARCHAR(100)` · `phone VARCHAR(20)` (нормализовано `+7XXXXXXXXXX`)
  · `honey VARCHAR(100)` · `comment TEXT NULL` · `created_at TIMESTAMPTZ default now()`
  · индекс по `created_at`.
- `alembic/env.py` берёт `DATABASE_URL` из окружения; миграции применяются
  entrypoint'ом контейнера api (compose) — в k8s при HPA>1: запустить
  `alembic upgrade head` вручную ДО скейл-апа (ограничение задокументировано).

## 3. API-контракт

| Метод | Путь | Результат |
|---|---|---|
| POST | `/api/v1/orders` | `201 {id, created_at}` / `422` (Pydantic JSON) |
| GET | `/health` | `{"status":"ok"}` (liveness) |
| GET | `/health/ready` | пинг БД → 200 / `503` (readiness) |

Body: `name` (2–100), `phone` (10–11 цифр; `8…`→`+7…`), `honey` (2–100),
`comment?` (≤500). Версионирование `/v1` с первого дня. Тесты без инфраструктуры
(SQLite in-memory через DI, фабрика `create_app`).

## 4. Docker Compose — «запуск проекта целиком»

```
docker compose up --build
→ web: http://localhost:3000 (лендинг)
→ api: http://localhost:8000/docs (Swagger)
→ postgres: localhost:5432 (medovaya/medovaya/medovaya)
```

## 5. k8s

- **api**: Deployment (nonroot, seccomp RuntimeDefault, requests 100m/128Mi,
  limits 500m/256Mi, preferred anti-affinity; probes liveness `/health`,
  readiness `/health/ready`), Service (80→8000), **HPA 1→5 по CPU 70 %**,
  ConfigMap (ENV/CORS/LOG_LEVEL), Secret (DATABASE_URL; шаблон).
- **web**: Deployment + Service (SSG-статика).
- **Ingress**: `/api/* → api` (масштабируется HPA), `/ → web`.
- БД — внешняя (managed PG); в манифестах только `DATABASE_URL`.
- Валидация: `kubectl apply -f deploy/k8s/ --dry-run=client`.

## 6. Шаги

| # | Шаг | Результат |
|---|-----|-----------|
| 0 | `plan/PLAN-BACKEND.md` | план зафиксирован |
| 1 | `git mv` Next.js → `web/` (tracked-файлы, `public/`, `src/`); `node_modules`/`.next` в корне удалить; `.gitignore` + Python-секция; проверить `npm run lint`+`build` в `web/` | чистое моно-репо |
| 2 | Python 3.12 (winget → fallback `uv`); старт Docker Desktop, проверка `docker info` | среда |
| 3 | Каркас `api/`: venv, `requirements*.txt`, `create_app`, config, `/health` + `/health/ready` | приложение поднимается |
| 4 | Alembic: `env.py`, `0001_create_orders` (upgrade/downgrade) | структура БД под версией |
| 5 | `POST /api/v1/orders`: schema, нормализация телефона, репозиторий, 201/422 | эндпоинт |
| 6 | pytest: 201 + persist, 422 телефон/имя/комментарий | зелёные тесты |
| 7 | `compose.yaml`, `.env.example`, `api/Dockerfile` (+entrypoint), `web/Dockerfile` (standalone), `.dockerignore` ×2; `docker compose up --build` | стек одной командой |
| 8 | Проводка фронта: `rewrites` (API_PROXY_TARGET), `order-form.tsx` → POST, `lib/api.ts`; E2E: форма → запись в Postgres | заявка долетает |
| 9 | `deploy/k8s/*.yaml` + `kubectl --dry-run=client` | манифесты готовы |
| 10 | Обновить `CONTEXT.md` и `LOCAL_DEV.md` (секция «Запуск через Docker Compose») | документация |
| 11 | Коммиты: `refactor:` → `feat(api):` → `feat(docker):` → `feat(deploy):` → `docs:` (пуш — владельцу) | в git |

## 7. DoD

- [ ] `web/` и `api/` — отдельные директории со своими Dockerfile/конфигами; общих исходников нет
- [ ] `web/`: `npm run lint` + `npm run build` ✓; `api/`: `pytest` ✓
- [ ] `docker compose up` → лендинг :3000, Swagger :8000/docs, postgres healthy
- [ ] Заявка с лендинга записана в `orders` (проверено `SELECT` из psql)
- [ ] `alembic upgrade head` / `downgrade` работают
- [ ] YAML валидны `--dry-run=client`; HPA/probes/ресурсы на месте
- [ ] `CONTEXT.md` + `LOCAL_DEV.md` актуальны (в т.ч. инструкция по compose)

## 8. Риски / замечания

- Python в системе 3.9 — ставим 3.12 (winget/uv); без 3.11+ dev-цикл api — только через docker.
- PPR/`cacheComponents` (Next 16) + `output: 'standalone'` — не проверено; фолбэк:
  `cacheComponents: false` (страница 100% SSG, потери ноль).
- Конкурентный alembic при HPA>1: миграции — до скейл-апа (задокументировано).
- `plan.md` (корень) удалён владельцем — ограничение «только фронт» снято; `README.md` — не трогать.
- Пуш в GitHub из среды агента не работает (SSH) — коммиты локальные, пуш — владельцу.


- `web` → `api` через `rewrites /api/* → http://api:8000` (env `API_PROXY_TARGET`,
  дефолт `http://localhost:8000` для локального не-docker режима).
- `api` → `postgres` через `DATABASE_URL=postgresql+psycopg://…@postgres:5432/medovaya`;
  `depends_on: postgres (healthy)` → миграции → uvicorn.
- Приёмка E2E: заявка из формы → `docker compose exec postgres psql -c "SELECT * FROM orders"`.
