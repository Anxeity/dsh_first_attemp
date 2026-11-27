"use client";

import { useState } from "react";
import { faqItems } from "@/lib/content";
import { IconChevronDown } from "./icons";

export default function Faq() {
  const [openIndex, setOpenIndex] = useState<number | null>(0);

  return (
    <section id="faq" aria-labelledby="faq-title" className="scroll-mt-24 py-16 md:py-24">
      <div className="mx-auto max-w-3xl px-4 sm:px-6">
        <h2
          id="faq-title"
          className="text-center font-display text-3xl font-bold tracking-tight sm:text-4xl"
        >
          Частые вопросы
        </h2>
        <p className="mt-4 text-center text-lg text-bark-700">
          Не нашли ответ — напишите нам, отвечаем быстро.
        </p>
        <div className="mt-10 divide-y divide-bark-900/10 rounded-2xl border border-bark-900/10 bg-white/70 shadow-card">
          {faqItems.map((item, index) => {
            const isOpen = openIndex === index;
            return (
              <div key={item.q}>
                <h3>
                  <button
                    type="button"
                    id={`faq-button-${index}`}
                    aria-expanded={isOpen}
                    aria-controls={`faq-panel-${index}`}
                    onClick={() => setOpenIndex(isOpen ? null : index)}
                    className="flex w-full items-center justify-between gap-4 px-6 py-5 text-left text-base font-semibold transition-colors hover:text-honey-600"
                  >
                    {item.q}
                    <IconChevronDown
                      className={`h-5 w-5 shrink-0 text-honey-500 transition-transform ${
                        isOpen ? "rotate-180" : ""
                      }`}
                    />
                  </button>
                </h3>
                <div
                  id={`faq-panel-${index}`}
                  role="region"
                  aria-labelledby={`faq-button-${index}`}
                  hidden={!isOpen}
                  className="px-6 pb-5 leading-relaxed text-bark-700"
                >
                  {item.a}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}
