/**
 * Клиент API для приёма заявок (бэкенд: FastAPI, api/).
 * Запросы уходят на относительный путь /api/* — их проксирует Next.js
 * (rewrites в next.config.ts) в dev, docker compose и за ингрессом.
 */

export interface OrderPayload {
  name: string;
  phone: string;
  honey: string;
  comment?: string;
}

export interface OrderResponse {
  id: string;
  created_at: string;
}

export class ApiError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "ApiError";
  }
}

export async function submitOrder(payload: OrderPayload): Promise<OrderResponse> {
  const response = await fetch("/api/v1/orders", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    throw new ApiError(
      `Не удалось отправить заявку (HTTP ${response.status}). Попробуйте ещё раз или позвоните нам.`,
    );
  }
  return (await response.json()) as OrderResponse;
}
