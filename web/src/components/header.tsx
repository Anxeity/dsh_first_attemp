"use client";

import { useEffect, useState } from "react";
import { site } from "@/lib/site";
import { IconMenu, IconPhone, IconX, LogoMark } from "./icons";

const navLinks = [
  { href: "#about", label: "О ферме" },
  { href: "#honey", label: "Мёд" },
  { href: "#reviews", label: "Отзывы" },
  { href: "#faq", label: "Вопросы" },
];

export default function Header() {
  const [open, setOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 8);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  return (
    <header
      className={`sticky top-0 z-50 border-b border-bark-900/10 bg-cream/90 backdrop-blur transition-shadow ${
        scrolled ? "shadow-card" : ""
      }`}
    >
      <div className="mx-auto flex h-16 max-w-6xl items-center justify-between gap-4 px-4 sm:px-6">
        <a
          href="#top"
          className="flex shrink-0 items-center gap-2.5"
          aria-label={`${site.name} — на главную`}
        >
          <LogoMark className="h-9 w-9" />
          <span className="font-display text-base font-semibold tracking-tight sm:text-lg">
            {site.name}
          </span>
        </a>

        <nav aria-label="Основная навигация" className="hidden items-center gap-7 md:flex">
          {navLinks.map((link) => (
            <a
              key={link.href}
              href={link.href}
              className="text-sm font-medium text-bark-700 transition-colors hover:text-bark-900"
            >
              {link.label}
            </a>
          ))}
        </nav>

        <div className="flex items-center gap-3">
          <a
            href={site.phoneHref}
            className="hidden items-center gap-2 text-sm font-semibold text-bark-800 transition-colors hover:text-honey-600 lg:flex"
          >
            <IconPhone className="h-4 w-4" />
            {site.phoneDisplay}
          </a>
          <a href="#order" className="btn-primary hidden sm:inline-flex">
            Заказать мёд
          </a>
          <button
            type="button"
            className="inline-flex h-10 w-10 items-center justify-center rounded-xl border border-bark-900/15 text-bark-800 transition-colors hover:bg-honey-100 md:hidden"
            aria-expanded={open}
            aria-controls="mobile-menu"
            onClick={() => setOpen((value) => !value)}
          >
            <span className="sr-only">{open ? "Закрыть меню" : "Открыть меню"}</span>
            {open ? <IconX className="h-5 w-5" /> : <IconMenu className="h-5 w-5" />}
          </button>
        </div>
      </div>

      <nav
        id="mobile-menu"
        aria-label="Мобильная навигация"
        hidden={!open}
        className="border-t border-bark-900/10 bg-cream px-4 pt-3 pb-5 md:hidden"
      >
        <ul className="flex flex-col gap-1">
          {navLinks.map((link) => (
            <li key={link.href}>
              <a
                href={link.href}
                onClick={() => setOpen(false)}
                className="block rounded-lg px-3 py-2.5 text-base font-medium text-bark-800 transition-colors hover:bg-honey-100"
              >
                {link.label}
              </a>
            </li>
          ))}
        </ul>
        <div className="mt-4 flex flex-col gap-3">
          <a
            href={site.phoneHref}
            className="flex items-center gap-2 px-3 text-sm font-semibold text-bark-800"
          >
            <IconPhone className="h-4 w-4" />
            {site.phoneDisplay}
          </a>
          <a href="#order" onClick={() => setOpen(false)} className="btn-primary">
            Заказать мёд
          </a>
        </div>
      </nav>
    </header>
  );
}
