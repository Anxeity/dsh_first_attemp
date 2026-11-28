"use client";

/**
 * Виджет консультации клиентов: плавающая кнопка + панель-чат.
 *
 * Бэкенд — отдельный модуль widget/ (FastAPI, RAG + локальная LLM).
 * Запросы уходят на /widget/api/v1/chat — их проксирует route handler
 * src/app/widget/[...path]/route.ts (WIDGET_PROXY_TARGET). Контакты для
 * деградации «позвоните нам» — из lib/site.ts (правило 2 CONTEXT.md).
 */

import {
  useCallback,
  useEffect,
  useLayoutEffect,
  useRef,
  useState,
  type FormEvent,
} from "react";
import { IconChat, IconSend, IconX } from "@/components/icons";
import { sendChatMessage, type ChatHistoryMessage } from "@/lib/api";
import { site } from "@/lib/site";

interface Message {
  role: "user" | "assistant";
  content: string;
}

const GREETING =
  "Здравствуйте! Я — консультант пасеки «Медовая слобода». Спросите про сорта мёда, цены, доставку или хранение — отвечу по нашим данным. Заказ можно оформить прямо в чате — нажмите кнопку «Создать заказ». Если не смогу помочь — подскажу, как связаться с пасечником.";

/** Сообщение кнопки «Создать заказ»: консультант уточнит данные и
 *  создаст заказ через MCP (модуль mcp/ → REST api/). */
const ORDER_MESSAGE = "Хочу заказать мёд";

const QUICK_QUESTIONS = [
  "Как заказать мёд?",
  "Какой сорт мёда выбрать?",
  "Сколько стоит мёд?",
  "Как доставляете заказы?",
];

export default function ChatWidget() {
  const [open, setOpen] = useState(false);
  const [messages, setMessages] = useState<Message[]>([
    { role: "assistant", content: GREETING },
  ]);
  const [input, setInput] = useState("");
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const buttonRef = useRef<HTMLButtonElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const scrollRef = useRef<HTMLDivElement>(null);

  // Автопрокрутка к последнему сообщению.
  useLayoutEffect(() => {
    const node = scrollRef.current;
    if (node) node.scrollTop = node.scrollHeight;
  }, [messages, pending]);

  // При открытии — фокус в поле ввода (а11y).
  useEffect(() => {
    if (open) inputRef.current?.focus();
  }, [open]);

  const close = useCallback(() => {
    setOpen(false);
    buttonRef.current?.focus();
  }, []);

  // Esc закрывает панель.
  useEffect(() => {
    if (!open) return;
    function onKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") close();
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [open, close]);

  const send = useCallback(
    async (raw: string) => {
      const content = raw.trim();
      if (!content || pending) return;
      // Приветствие статичное — в историю диалога не уходит.
      const history: ChatHistoryMessage[] = messages
        .slice(1)
        .map(({ role, content: text }) => ({ role, content: text }));
      setPending(true);
      setError(null);
      setMessages((prev) => [...prev, { role: "user", content }]);
      setInput("");
      try {
        const reply = await sendChatMessage(content, history);
        setMessages((prev) => [
          ...prev,
          { role: "assistant", content: reply.reply },
        ]);
      } catch (err) {
        setError(
          err instanceof Error
            ? err.message
            : "Неизвестная ошибка. Попробуйте ещё раз.",
        );
      } finally {
        setPending(false);
      }
    },
    [messages, pending],
  );

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void send(input);
  }

  return (
    <>
      <button
        ref={buttonRef}
        type="button"
        aria-expanded={open}
        aria-controls="chat-widget-panel"
        aria-label={open ? "Закрыть чат с консультантом" : "Открыть чат с консультантом"}
        onClick={() => (open ? close() : setOpen(true))}
        className="fixed bottom-5 right-5 z-50 flex h-14 w-14 items-center justify-center rounded-full bg-honey-400 text-bark-900 shadow-soft transition-colors hover:bg-honey-300"
      >
        {open ? <IconX className="h-6 w-6" /> : <IconChat className="h-7 w-7" />}
      </button>

      {open && (
        <section
          id="chat-widget-panel"
          role="dialog"
          aria-label="Чат с консультантом пасеки"
          className="fixed bottom-24 right-5 z-50 flex w-[min(24rem,calc(100vw-2.5rem))] flex-col overflow-hidden rounded-2xl border border-bark-900/10 bg-white shadow-soft"
          style={{ maxHeight: "min(70vh, 32rem)" }}
        >
          <header className="flex items-center justify-between gap-3 bg-honey-400 px-4 py-3">
            <div>
              <h2 className="font-display text-sm font-bold text-bark-900">
                Консультант пасеки
              </h2>
              <p className="text-xs text-bark-700">
                отвечает по нашим данным о мёде
              </p>
            </div>
            <button
              type="button"
              onClick={close}
              aria-label="Закрыть чат"
              className="rounded-lg p-1.5 text-bark-900 transition-colors hover:bg-honey-300"
            >
              <IconX className="h-5 w-5" />
            </button>
          </header>

          <div
            ref={scrollRef}
            role="log"
            aria-live="polite"
            className="flex-1 space-y-3 overflow-y-auto bg-cream p-4"
          >
            {messages.map((message, index) => (
              <p
                key={index}
                className={
                  message.role === "user"
                    ? "ml-auto w-fit max-w-[85%] rounded-2xl rounded-br-sm bg-honey-200 px-3.5 py-2.5 text-sm leading-relaxed text-bark-900"
                    : "w-fit max-w-[85%] rounded-2xl rounded-bl-sm bg-white px-3.5 py-2.5 text-sm leading-relaxed text-bark-900 shadow-card"
                }
              >
                {message.content}
              </p>
            ))}

            {pending && (
              <div
                role="status"
                aria-label="Консультант печатает"
                className="w-fit rounded-2xl rounded-bl-sm bg-white px-3.5 py-3 shadow-card"
              >
                <span className="flex gap-1" aria-hidden="true">
                  <span className="h-2 w-2 animate-pulse rounded-full bg-bark-400" />
                  <span className="h-2 w-2 animate-pulse rounded-full bg-bark-400 [animation-delay:150ms]" />
                  <span className="h-2 w-2 animate-pulse rounded-full bg-bark-400 [animation-delay:300ms]" />
                </span>
              </div>
            )}

            {error && (
              <p
                role="alert"
                className="rounded-xl bg-red-50 px-3.5 py-3 text-sm leading-relaxed text-red-700"
              >
                {error}{" "}
                <a href={site.phoneHref} className="font-semibold underline">
                  {site.phoneDisplay}
                </a>
              </p>
            )}

            {messages.length === 1 && !pending && (
              <div className="flex flex-wrap gap-2 pt-1" aria-label="Быстрые вопросы">
                {QUICK_QUESTIONS.map((question) => (
                  <button
                    key={question}
                    type="button"
                    onClick={() => void send(question)}
                    className="rounded-full border border-honey-400/60 bg-white px-3 py-1.5 text-xs font-semibold text-bark-800 transition-colors hover:bg-honey-100"
                  >
                    {question}
                  </button>
                ))}
              </div>
            )}
          </div>

          <div className="bg-white px-3 pt-3">
            <button
              type="button"
              onClick={() => void send(ORDER_MESSAGE)}
              disabled={pending}
              aria-label="Начать оформление заказа через чат"
              className="btn-ghost w-full text-sm font-semibold disabled:cursor-not-allowed disabled:opacity-60"
            >
              Создать заказ
            </button>
          </div>

          <form
            onSubmit={handleSubmit}
            className="flex items-center gap-2 border-t border-bark-900/10 bg-white p-3"
          >
            <label htmlFor="chat-widget-input" className="sr-only">
              Ваш вопрос
            </label>
            <input
              id="chat-widget-input"
              ref={inputRef}
              type="text"
              value={input}
              onChange={(event) => setInput(event.target.value)}
              placeholder="Спросите про мёд, цены, доставку…"
              autoComplete="off"
              maxLength={500}
              disabled={pending}
              className="input flex-1"
            />
            <button
              type="submit"
              disabled={pending || input.trim().length === 0}
              aria-label="Отправить вопрос"
              className="btn-primary shrink-0 px-3.5 py-2.5 disabled:cursor-not-allowed disabled:opacity-60"
            >
              <IconSend className="h-4 w-4" />
              <span className="sr-only">Отправить</span>
            </button>
          </form>
        </section>
      )}
    </>
  );
}