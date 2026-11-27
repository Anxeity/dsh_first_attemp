"use client";

import { useState, type FormEvent } from "react";
import { honeys } from "@/lib/content";
import { site } from "@/lib/site";

type Errors = { name?: string; phone?: string };

const MIXED_OPTION = "Несколько сортов";

export default function OrderForm() {
  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");
  const [honey, setHoney] = useState(honeys[0].name);
  const [comment, setComment] = useState("");
  const [errors, setErrors] = useState<Errors>({});
  const [sent, setSent] = useState(false);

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

  function buildMessage(): string {
    const lines = [
      "Здравствуйте! Хочу заказать мёд.",
      `Имя: ${name.trim()}`,
      `Телефон: ${phone.trim()}`,
      `Сорт: ${honey}`,
    ];
    if (comment.trim()) {
      lines.push(`Комментарий: ${comment.trim()}`);
    }
    return lines.join("\n");
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!validate()) {
      return;
    }
    setSent(true);
  }

  const whatsappLink = `https://wa.me/${site.whatsapp}?text=${encodeURIComponent(buildMessage())}`;
  const telegramLink = `https://t.me/${site.telegram}`;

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

        {sent ? (
          <div
            role="status"
            className="mt-8 rounded-2xl border border-honey-400/60 bg-white p-8 text-center shadow-card"
          >
            <h3 className="font-display text-xl font-semibold">Заявка готова</h3>
            <p className="mt-3 leading-relaxed text-bark-700">
              Отправьте её нам в удобный мессенджер — мы подтвердим наличие и
              рассчитаем доставку в течение часа.
            </p>
            <div className="mt-6 flex flex-wrap justify-center gap-4">
              <a
                href={whatsappLink}
                target="_blank"
                rel="noopener noreferrer"
                className="btn-primary"
              >
                Отправить в WhatsApp
              </a>
              <a
                href={telegramLink}
                target="_blank"
                rel="noopener noreferrer"
                className="btn-ghost"
              >
                Написать в Telegram
              </a>
            </div>
            <button
              type="button"
              onClick={() => setSent(false)}
              className="mt-6 text-sm font-medium text-bark-700 underline underline-offset-4 transition-colors hover:text-bark-900"
            >
              ← Изменить заявку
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
                {honeys.map((h) => (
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

            <button type="submit" className="btn-primary mt-6 w-full">
              Отправить заявку
            </button>
            <p className="mt-4 text-xs leading-relaxed text-bark-600">
              Нажимая кнопку, вы соглашаетесь с обработкой персональных данных.
              Заявка уходит нам в WhatsApp или Telegram — без рассылок и спама.
            </p>
          </form>
        )}
      </div>
    </section>
  );
}
