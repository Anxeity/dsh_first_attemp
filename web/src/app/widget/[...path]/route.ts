import { NextResponse, type NextRequest } from "next/server";

/**
 * Прокси запросов /widget/* на бэкенд консультанта (FastAPI, модуль widget/).
 *
 * Тот же паттерн, что и api/[...path]/route.ts (правило 6.7 CONTEXT.md:
 * rewrites «зашиваются» в билд — адрес читаем из process.env на каждый
 * запрос):
 *   — docker compose: http://widget:8100 (compose.yaml);
 *   — локальная разработка без docker: http://localhost:8100.
 */
const WIDGET_API_BASE = process.env.WIDGET_PROXY_TARGET ?? "http://localhost:8100";

interface ProxyContext {
  params: Promise<{ path: string[] }>;
}

async function proxy(request: NextRequest, context: ProxyContext) {
  const { path } = await context.params;
  const target = `${WIDGET_API_BASE}/${path.join("/")}`;

  const upstream = await fetch(target, {
    method: request.method,
    headers: {
      "content-type": request.headers.get("content-type") ?? "application/json",
    },
    // GET/HEAD не несут тела; для остальных методов пересылаем JSON.
    body:
      request.method === "GET" || request.method === "HEAD"
        ? undefined
        : await request.text(),
    cache: "no-store",
  });

  const body = await upstream.text();
  return new NextResponse(body, {
    status: upstream.status,
    headers: {
      "content-type":
        upstream.headers.get("content-type") ?? "application/json",
    },
  });
}

export { proxy as GET, proxy as POST, proxy as PUT, proxy as DELETE };
