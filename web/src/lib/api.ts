/**
 * Клиент API для приёма заявок (бэкенд: FastAPI, api/).
 * Запросы уходят на относительный путь /api/* — их проксирует route handler
 * (src/app/api/[...path]/route.ts) в dev, docker compose и за ингрессом.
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

/* ------------------------------------------------------------------ */
/* Виджет консультации (бэкенд: FastAPI, отдельный модуль widget/)    */
/* Запросы уходят на /widget/api/* — их проксирует route handler     */
/* src/app/widget/[...path]/route.ts на WIDGET_PROXY_TARGET.          */
/* ------------------------------------------------------------------ */

export interface ChatHistoryMessage {
  role: "user" | "assistant";
  content: string;
}

export interface ChatSource {
  title: string;
  excerpt: string;
  score: number;
}

export interface ChatReply {
  reply: string;
  sources: ChatSource[];
  model: string;
}

/** Сколько последних сообщений шлём бэкенду как контекст диалога. */
const CHAT_HISTORY_WINDOW = 6;

export async function sendChatMessage(
  message: string,
  history: ChatHistoryMessage[] = [],
): Promise<ChatReply> {
  const trimmedHistory = history.slice(-CHAT_HISTORY_WINDOW);
  const response = await fetch("/widget/api/v1/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message, history: trimmedHistory }),
  });
  if (!response.ok) {
    let detail = "";
    try {
      const data = (await response.json()) as { detail?: string };
      detail = data.detail ?? "";
    } catch {
      // тело не JSON (например, срез прокси) — используем заготовку ниже
    }
    throw new ApiError(
      detail ||
        `Консультант не ответил (HTTP ${response.status}). Попробуйте ещё раз.`,
    );
  }
  return (await response.json()) as ChatReply;
}

/* ------------------------------------------------------------------ */
/* Сорта мёда: GET /api/v1/honeys (таблица honeys в БД, сид 0002).    */
/* ------------------------------------------------------------------ */

/** Сорт мёда с ценами (схема ответа GET /api/v1/honeys; совпадает с content.ts). */
export interface Honey {
  id: string;
  name: string;
  origin: string;
  description: string;
  price500: number;
  price1000: number;
  color: string;
  badge?: string;
}

/**
 * Каталог сортов для формы заказа. При неудаче бросает ApiError —
 * форма делает fallback на статичный список из content.ts.
 */
export async function fetchHoneys(): Promise<Honey[]> {
  const response = await fetch("/api/v1/honeys", { cache: "no-store" });
  if (!response.ok) {
    throw new ApiError(`Не удалось загрузить список сортов (HTTP ${response.status})`);
  }
  const data = (await response.json()) as Honey[];
  if (!Array.isArray(data) || data.length === 0) {
    throw new ApiError("Список сортов пуст");
  }
  return data;
}
