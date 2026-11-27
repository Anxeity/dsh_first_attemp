import { site } from "@/lib/site";
import Year from "./year";
import { IconClock, IconMapPin, IconPhone, LogoMark } from "./icons";

export default function Footer() {
  return (
    <footer className="bg-bark-900 text-cream">
      <div className="mx-auto grid max-w-6xl gap-10 px-4 py-14 sm:px-6 md:grid-cols-3">
        <div>
          <div className="flex items-center gap-2.5">
            <LogoMark className="h-9 w-9" onDark />
            <span className="font-display text-lg font-semibold">{site.name}</span>
          </div>
          <p className="mt-4 max-w-xs text-sm leading-relaxed text-cream/70">
            {site.tagline}. Разливаем в стекло и отправляем заказ в тот же день.
          </p>
        </div>

        <div>
          <h2 className="font-semibold">Контакты</h2>
          <ul className="mt-4 space-y-3 text-sm text-cream/80">
            <li className="flex gap-2.5">
              <IconMapPin className="h-4 w-4 shrink-0 text-honey-300" />
              {site.address}
            </li>
            <li>
              <a
                href={site.phoneHref}
                className="flex gap-2.5 transition-colors hover:text-honey-300"
              >
                <IconPhone className="h-4 w-4 shrink-0 text-honey-300" />
                {site.phoneDisplay}
              </a>
            </li>
            <li className="flex gap-2.5">
              <IconClock className="h-4 w-4 shrink-0 text-honey-300" />
              {site.hours}
            </li>
          </ul>
        </div>

        <div>
          <h2 className="font-semibold">Мы на связи</h2>
          <ul className="mt-4 space-y-3 text-sm">
            <li>
              <a
                href={`https://wa.me/${site.whatsapp}`}
                target="_blank"
                rel="noopener noreferrer"
                className="text-cream/80 transition-colors hover:text-honey-300"
              >
                WhatsApp
              </a>
            </li>
            <li>
              <a
                href={`https://t.me/${site.telegram}`}
                target="_blank"
                rel="noopener noreferrer"
                className="text-cream/80 transition-colors hover:text-honey-300"
              >
                Telegram
              </a>
            </li>
            <li>
              <a
                href={`mailto:${site.email}`}
                className="text-cream/80 transition-colors hover:text-honey-300"
              >
                {site.email}
              </a>
            </li>
          </ul>
        </div>
      </div>
      <div className="border-t border-white/10">
        <p className="mx-auto max-w-6xl px-4 py-6 text-xs text-cream/60 sm:px-6">
          © <Year /> {site.name}. Информация на сайте не является публичной офертой.
        </p>
      </div>
    </footer>
  );
}
