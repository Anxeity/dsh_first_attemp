# Инструкция по локальному запуску

## Требования

- **Node.js ≥ 20** (LTS). Проверялось на: Node v26.13.1
- **npm ≥ 10**. Проверялось на: npm 11.20.0

## Установка

```powershell
npm install
```

## Команды

| Команда | Назначение |
|---|---|
| `npm run dev` | Dev-сервер с hot reload → http://localhost:3000 |
| `npm run build` | Продакшен-сборка (статическая генерация, Turbopack) |
| `npm run start` | Запуск продакшен-сборки (сначала `npm run build`) |
| `npm run lint` | ESLint (`next/core-web-vitals` + `next/typescript`) |

По умолчанию порт **3000**. Занят порт — закройте dev-сервер
или смените порт: `npm run dev -- -p 3001`.

## Структура проекта

```
src/
  app/
    layout.tsx    — метаданные (title/OG/Twitter), шрифты, skip-link
    page.tsx      — сборка страницы + JSON-LD (Farm, Product, FAQPage)
    globals.css   — дизайн-токены «мёд», hex-паттерн, анимации
    icon.svg      — favicon
    robots.ts     — robots.txt
  components/     — секции лендинга (Header … Footer) и SVG-иконки
  lib/
    site.ts       — контакты и данные сайта (плейсхолдеры — здесь)
    content.ts    — мёд, цены, отзывы, FAQ, преимущества, шаги
```

## Кастомизация

- **Контакты** (название, телефон, WhatsApp, Telegram, e-mail, адрес) — `src/lib/site.ts`.
- **Контент** (сорта, цены, отзывы, FAQ, преимущества, шаги производства) — `src/lib/content.ts`.
- **Цвета/токены темы** — `@theme` в `src/app/globals.css`.
- **Шрифты** — `src/app/layout.tsx` (Manrope + Unbounded, кириллица, через `next/font`).
- **Реальные фото**: SVG-иллюстрации лежат в `src/components/illustrations.tsx`.
  Чтобы подставить реальные фото, положите их в `public/` и используйте
  `next/image` в соответствующих секциях.

## Чек-лист: замена плейсхолдеров

- [ ] `src/lib/site.ts`: телефон `+7 (900) 000-00-00`, WhatsApp `79000000000`,
      Telegram `@medovaya_sloboda`, e-mail, адрес
- [ ] `src/app/layout.tsx`: `metadataBase` (`https://medovaya-sloboda.example` → ваш домен)
- [ ] `src/app/page.tsx`: `@id` и URL в JSON-LD
- [ ] `src/lib/content.ts`: цены сортов, отзывы
- [ ] `src/components/illustrations.tsx`: SVG-иллюстрации → реальные фото

## Деплой (опционально)

- **Vercel** (рекомендуется): `npx vercel` или импорт репозитория в web-интерфейсе.
- Любой Node-хостинг: `npm run build && npm run start` (нужен запущенный Node-процесс).
- Чистый статик-хостинг: добавьте в `next.config.ts` `output: 'export'`
  и собирайте через `npm run build` — артефакт появится в папке `out/`.
