# CONTEXT — контекст проекта для будущих сессий

> **Назначение файла:** единая точка входа для AI-агента или разработчика,
> возвращающегося к проекту. Прочитать этот файл ДО начала работы.
> Дата актуальности: 27.11.2026 (до обновления — перечитать секцию 2 и git log).

## 1. Что это за проект

Одностраничный лендинг **«Медовая слобода»** для продажи мёда с собственной
пасеки. Русский язык, mobile-first. Продакшн-сборка — статическая (SSG).

- **Основное ограничение:** ТОЛЬКО ФРОНТЕНД (зафиксировано в `plan.md` в корне).
  Нет бэкенда, нет API-роутов. Форма заказа отправляет готовую заявку
  в WhatsApp/Telegram.
- **Remote:** `git@github.com:Anxeity/dsh_first_attemp.git` (ветка `main`).

## 2. Текущее состояние (27.11.2026)

- [x] Весь план `plan/PLAN.md` выполнен (10/10 шагов)
- [x] `npm run lint` — чисто; `npm run build` — успешно (SSG: `/`, `/_not-found`, `/icon.svg`, `/robots.txt`)
- [x] Живой `npm run start` проверен по HTTP (title, JSON-LD, H1, форма, robots.txt)
- [x] Документация: `plan/PLAN.md` (план), `LOCAL_DEV.md` (локальный запуск), этот файл
- [x] Закоммичено и запушено: `e80db0d` (HEAD -> main, origin/main)
- [ ] **Перед реальным запуском:** заменить плейсхолдеры (секция 7)

История: `fe2933b` (README) → `93bfb63` (manual commit) → `30b6f68`
(feat: landing, 31 файл) → `e80db0d` (Frist prototype. Only Web.).

## 3. Стек

| Технология | Версия | Примечание |
|---|---|---|
| Node.js | ≥ 20 (проверялось 26.13.1) | LTS |
| Next.js | 16.4.6 | App Router, **Turbopack**, PPR/Partial Prefetching включены |
| React | 19.3.0 | |
| Tailwind CSS | 4.3.3 | через `@tailwindcss/turbopack`, токены в `@theme` |
| TypeScript | 5.x | `@/*` → `src/*` |
| ESLint | 9 | `next/core-web-vitals` + `next/typescript` |
| Шрифты | Manrope + Unbounded | `next/font/google`, поднаборы latin+cyrillic, скачиваются при сборке (нужна сеть) |

**Никаких других библиотек нет.** Не добавлять зависимости без явной нужды.

## 4. Структура и роли файлов

```
plan/PLAN.md         — детальный план проекта (секции, шаги, DoD) — ИСТОЧНИК ТРЕБОВАНИЙ
LOCAL_DEV.md         — инструкция по локальному запуску и кастомизации
CONTEXT.md           — ЭТОТ ФАЙЛ
plan.md              — однострочное ограничение владельца: «Только фронт» (НЕ ТРОГАТЬ)
README.md            — краткое описание (владельца)
src/
  app/
    layout.tsx       — metadata (title/OG/Twitter), шрифты, skip-link. Домен-плейсхолдер metadataBase
    page.tsx         — сборка страницы + JSON-LD (Farm, Product, FAQPage)
    globals.css      — дизайн-токены «мёд» (@theme), hex-паттерн, анимации, prefers-reduced-motion
    icon.svg         — favicon
    robots.ts        — robots.txt
  components/
    header.tsx       — sticky-шапка, бургер (client)
    hero.tsx         — hero + SVG-иллюстрация
    about.tsx        — о ферме
    products.tsx     — карточки сортов (данные из lib/content.ts)
    benefits.tsx, process.tsx, testimonials.tsx
    faq.tsx          — аккордеон (client)
    order-form.tsx   — валидация + WhatsApp/Telegram (client)
    footer.tsx       — футер (клиентский компонент Year — см. правило 6.8)
    icons.tsx        — SVG-иконки, LogoMark
    illustrations.tsx — SVG-иллюстрации (заменить реальными фото при запуске)
    year.tsx         — клиентский год для копирайта
  lib/
    site.ts          — ВСЕ контакты/названия — ЕДИНАЯ ТОЧКА ИЗМЕНЕНИЯ
    content.ts       — ВСЕ контентные данные: мёд, цены, отзывы, FAQ, преимущества, шаги
```

## 5. Как работать (быстрый старт)

```powershell
npm install        # установка
npm run dev        # dev-сервер → http://localhost:3000
npm run build      # продакшен-сборка
npm run start      # запуск сборки
npm run lint       # линтер
```

Подробности — в `LOCAL_DEV.md`.

## 6. Правила проекта (соблюдать в каждой сессии)

1. **Только фронтенд.** Не создавать API-роуты и бэкенд (требование владельца, `plan.md`).
2. **Контакты** меняются только в `src/lib/site.ts`. **Контент** (цены, отзывы, FAQ) — только в `src/lib/content.ts`.
   Не хардкодить данные в компонентах.
3. **Цвета/типографика** — только через токены `@theme` в `src/app/globals.css`
   (honey-*, bark-*, cream). Не вводить новые цвета без расширения токенов.
4. **Доступность не ухудшать:** семантика, один H1, aria-атрибуты интерактива,
   `focus-visible`, `prefers-reduced-motion` уже в base-стилях.
5. **Mobile-first:** стили сначала без префиксов, затем `sm:/md:/lg:` (360px → 1440px).
6. **SEO-слой** (metadata, JSON-LD, robots) — сохранять и синхронизировать
   с изменениями контента (JSON-LD в `page.tsx` частично генерируется из `content.ts`).
7. **Коммиты:** conventional style (`feat:`, `fix:`, `docs:`, `chore:`),
   осмысленные сообщения. Пуш из этой среды НЕ работает (см. 9.1) —
   коммитить локально, пуш — владельцу.
8. **Ограничения Next.js 16 (PPR):**
   - запрещено `new Date()` (и прочие «нестабильные» значения) в серверных
     компонентах при статической генерации — паттерн: клиентский компонент
     (пример: `src/components/year.tsx`);
   - не включать `output: 'export'` без задачи (текущая сборка — `next start`).
9. **Проверять результат:** после правок — `npm run lint` + `npm run build`;
   при изменении страницы — `npm run start` и проверка по HTTP.

## 7. Чек-лист перед релизом (плейсхолдеры)

- [ ] `src/lib/site.ts`: название, телефон `+7 (900) 000-00-00`,
      WhatsApp `79000000000`, Telegram `@medovaya_sloboda`, e-mail, адрес, часы
- [ ] `src/app/layout.tsx`: `metadataBase` = `https://medovaya-sloboda.example` → реальный домен
- [ ] `src/app/page.tsx`: URL в JSON-LD (`@id`, address)
- [ ] `src/lib/content.ts`: цены 4 сортов (420–1050 ₽ — выдуманы), отзывы — примеры
- [ ] `src/components/illustrations.tsx`: SVG → реальные фото (public/ + next/image)
- [ ] `LOCAL_DEV.md` и `plan/PLAN.md` §8 — дублирующие чек-листы

## 8. Ключевые решения (почему так)

- **Next.js вместо чистого HTML** — решение владельца; SSG даёт скорость статики +
  лёгкий путь к API-роутам в будущем.
- **Форма → WhatsApp/Telegram**, а не сервер — следствие «только фронт».
  Заявка формируется на клиенте (`order-form.tsx`, `buildMessage()`),
  пользователь сам нажимает кнопку мессенджера.
- **SVG вместо фото** — ноль сетевых запросов; при наличии реальных фото
  замена описана в LOCAL_DEV.md.
- **Без настроек сверх create-next-app** — `next.config.ts` по умолчанию.

## 9. Известные проблемы

1. **SSH-пуш из среды агента падает:** `git@github.com: Permission denied (publickey)`.
   Ключ `~/.ssh/id_rsa.pub` (SHA256:`p3Cj+I7Kva9O73ZemWLO0Iyj5Jyf1lj2V8K7gtw4eC4`)
   GitHub не принимает; владелец пушит из своей среды успешно.
   **Действие агента:** коммитить локально, не ретраить пуш по кругу, сообщать владельцу.
2. **Google Fonts при сборке** требует сети до fonts.gstatic.com;
   при её отсутствии — замена на системный стек в `layout.tsx`/`globals.css`.
3. `plan.md` и `README.md` в корне — файлы владельца; не редактировать
   без прямого запроса.

## 10. Ссылки

- План и требования: `plan/PLAN.md`
- Локальный запуск и кастомизация: `LOCAL_DEV.md`
- Документация Next.js 16: https://nextjs.org/docs (обращать внимание на PPR)

