import { NextResponse, type NextRequest } from "next/server";

/**
 * Прокси запросов /api/* на бэкенд (FastAPI).
 *
 * Почему Route Handler, а не rewrites из next.config.ts:
 * rewrites «зашиваются» в .next/routes-manifest.json в момент СБОРКИ
 * (next build), поэтому переменная окружения API_PROXY_TARGET в них
 * не подставится в рантайме контейнера. Здесь же адрес читается
 * из process.env на каждый запрос:
 *   — docker compose: http://api:8000 (compose.yaml);
 *   — Kubernetes: http://api:8000 (web-deployment.yaml);
 *   — локальная разработка без docker: http://localhost:8000.
 */
const API_BASE = process.env.API_PROXY_TARGET ?? "http://localhost:8000";

interface ProxyContext {
  params: Promise<{ path: string[] }>;
}

async function proxy(request: NextRequest, context: ProxyContext) {
  const { path } = await context.params;
  const target = `${API_BASE}/api/${path.join("/")}`;

  const upstream = await fetch(target, {
    method: request.method,
    headers: {
      "content-type": request.headers.get("content-type") ?? "application/json",
    },
    // GET/HEAD не несут тело; для остальных методов пересылаем JSON.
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
