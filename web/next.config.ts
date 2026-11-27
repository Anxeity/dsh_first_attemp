import type { NextConfig } from "next";

// Запросы /api/* проксируются на бэкенд (FastAPI) в рантайме
// route handler'ом src/app/api/[...path]/route.ts — адрес читается
// из API_PROXY_TARGET на каждый запрос (docker compose: http://api:8000,
// локально: http://localhost:8000). rewrites из конфига не используются:
// они «зашиваются» в билд и не подхватывают рантайм-переменные.

const nextConfig: NextConfig = {
  output: "standalone",
  cacheComponents: true,
  partialPrefetching: true,
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
