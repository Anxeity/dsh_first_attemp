"use client";

import { useEffect, useState, type FormEvent } from "react";
import { fetchHoneys, submitOrder, type Honey, type OrderResponse } from "@/lib/api";
import { honeys as staticHoneys } from "@/lib/content";

type Errors = { name?: string; phone?: string };

const MIXED_OPTION = "Несколько сортов";

export default function OrderForm() {
  // Сорта загружаются из API (GET /api/v1/honeys — таблица honeys в БД);
  // при недоступности API — статичный список из content.ts (degrade).
  const [honeyList, setHoneyList] = useState<Honey[]>(staticHoneys);
  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");
  const [honey, setHoney] = useState(staticHoneys[0].name);
  const [comment, setComment] = useState("");
  const [errors, setErrors] = useState<Errors>({});
  const [sending, setSending] = useState(false);
  const [serverError, setServerError] = useState<string | null>(null);
  const [result, setResult] = useState<OrderResponse | null>(null);

  useEffect(() => {
    let cancelled = false;
    fetchHoneys()
      .then((list) => {
        if (cancelled) return;
        setHoneyList(list);
        // Если выбранный сорт не найден в списке из API — берём первый
        // (нормализуем в том же колбэке, а не в отдельном effect).
        setHoney((current) =>
          list.some((h) => h.name === current) || current === MIXED_OPTION
            ? current
            : list[0].name,
        );
      })
      .catch(() => {
        // API недоступен — остаётся статичный список (деградация).
      });
    return () => {
      cancelled = true;
    };
  }, []);

  function validate(): boolean {
    const next: Errors = {};
    if (name.trim().length < 2) {
      next.name = "Укажите имя — минимум 2 символа";
    }
    const digits = phone.replace(/\D/g, "");
    if (digits.length < 10 || digits.length > 11) {
      next.phone = "Укажите телефон в формате +7 900 000-00-00";
    }
    setErrors(next);
    return Object.keys(next).length === 0;
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!validate()) {
      return;
    }
    setSending(true);
    setServerError(null);
    try {
      const response = await submitOrder({
        name: name.trim(),
        phone: phone.trim(),
        honey,
        comment: comment.trim() || undefined,
      });
      setResult(response);
    } catch (error) {
      setServerError(
        error instanceof Error ? error.message : "Неизвестная ошибка. Попробуйте ещё раз.",
      );
    } finally {
      setSending(false);
    }
  }

  function resetForm() {
    setName("");
    setPhone("");
    setHoney(honeyList[0].name);
    setComment("");
    setErrors({});
    setServerError(null);
    setResult(null);
  }

  return (
    <section
      id="order"
      aria-labelledby="order-title"
      className="hex-pattern scroll-mt-24 py-16 md:py-24"
    >
      <div className="mx-auto max-w-3xl px-4 sm:px-6">
        <h2
          id="order-title"
          className="text-center font-display text-3xl font-bold tracking-tight sm:text-4xl"
        >
          Заказать мёд
        </h2>
        <p className="mt-4 text-center text-lg text-bark-700">
          Оставьте заявку — назовём наличие, стоимость и сроки доставки.
        </p>

        {result ? (
          <div
            role="status"
            className="mt-8 rounded-2xl border border-honey-400/60 bg-white p-8 text-center shadow-card"
          >
            <h3 className="font-display text-xl font-semibold">Заявка принята</h3>
            <p className="mt-3 leading-relaxed text-bark-700">
              Номер заявки:{" "}
              <span className="break-all font-semibold text-bark-900">{result.id}</span>
            </p>
            <p className="mt-3 leading-relaxed text-bark-700">
              Мы свяжемся с вами в течение часа в рабочее время, чтобы подтвердить
              наличие и рассчитать доставку.
            </p>
            <button type="button" onClick={resetForm} className="btn-ghost mt-6">
              Оформить ещё одну заявку
            </button>
          </div>
        ) : (
          <form
            onSubmit={handleSubmit}
            noValidate
            className="mt-8 rounded-2xl border border-bark-900/10 bg-white p-6 shadow-card sm:p-8"
          >
            <div className="grid gap-5 sm:grid-cols-2">
              <div>
                <label htmlFor="order-name" className="text-sm font-semibold">
                  Имя<span className="text-honey-600"> *</span>
                </label>
                <input
                  id="order-name"
                  name="name"
                  type="text"
                  autoComplete="name"
                  placeholder="Как к вам обращаться"
                  className="input mt-1.5"
                  value={name}
                  onChange={(event) => setName(event.target.value)}
                  aria-invalid={errors.name ? true : undefined}
                  aria-describedby={errors.name ? "order-name-error" : undefined}
                />
                {errors.name && (
                  <p
                    id="order-name-error"
                    role="alert"
                    className="mt-1.5 text-sm font-medium text-red-700"
                  >
                    {errors.name}
                  </p>
                )}
              </div>
              <div>
                <label htmlFor="order-phone" className="text-sm font-semibold">
                  Телефон<span className="text-honey-600"> *</span>
                </label>
                <input
                  id="order-phone"
                  name="phone"
                  type="tel"
                  inputMode="tel"
                  autoComplete="tel"
                  placeholder="+7 900 000-00-00"
                  className="input mt-1.5"
                  value={phone}
                  onChange={(event) => setPhone(event.target.value)}
                  aria-invalid={errors.phone ? true : undefined}
                  aria-describedby={errors.phone ? "order-phone-error" : undefined}
                />
                {errors.phone && (
                  <p
                    id="order-phone-error"
                    role="alert"
                    className="mt-1.5 text-sm font-medium text-red-700"
                  >
                    {errors.phone}
                  </p>
                )}
              </div>
            </div>

            <div className="mt-5">
              <label htmlFor="order-honey" className="text-sm font-semibold">
                Сорт мёда
              </label>
              <select
                id="order-honey"
                name="honey"
                className="input mt-1.5"
                value={honey}
                onChange={(event) => setHoney(event.target.value)}
              >
                {honeyList.map((h) => (
                  <option key={h.id} value={h.name}>
                    {h.name} — от {h.price500} ₽
                  </option>
                ))}
                <option value={MIXED_OPTION}>{MIXED_OPTION}</option>
              </select>
            </div>

            <div className="mt-5">
              <label htmlFor="order-comment" className="text-sm font-semibold">
                Комментарий{" "}
                <span className="font-normal text-bark-600">(необязательно)</span>
              </label>
              <textarea
                id="order-comment"
                name="comment"
                rows={3}
                placeholder="Например: 2 банки по 500 г, доставка до двери"
                className="input mt-1.5 resize-y"
                value={comment}
                onChange={(event) => setComment(event.target.value)}
              />
            </div>

            {serverError && (
              <p
                role="alert"
                className="mt-4 rounded-xl bg-red-50 px-4 py-3 text-sm font-medium text-red-700"
              >
                {serverError}
              </p>
            )}

            <button
              type="submit"
              disabled={sending}
              className="btn-primary mt-6 w-full disabled:cursor-not-allowed disabled:opacity-60"
            >
              {sending ? "Отправляем..." : "Отправить заявку"}
            </button>
            <p className="mt-4 text-xs leading-relaxed text-bark-600">
              Нажимая кнопку, вы соглашаетесь с обработкой персональных данных.
              Заявка хранится у нас в безопасности — без рассылок и спама.
            </p>
          </form>
        )}
      </div>
    </section>
  );
}
