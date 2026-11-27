import type { Metadata, Viewport } from "next";
import { Manrope, Unbounded } from "next/font/google";
import "./globals.css";
import { site } from "@/lib/site";

const manrope = Manrope({
  subsets: ["latin", "cyrillic"],
  variable: "--font-manrope",
  display: "swap",
});

const unbounded = Unbounded({
  subsets: ["latin", "cyrillic"],
  variable: "--font-unbounded",
  display: "swap",
});

export const metadata: Metadata = {
  metadataBase: new URL("https://medovaya-sloboda.example"),
  title: {
    default: `${site.name} — натуральный мёд с собственной пасеки`,
    template: `%s — ${site.name}`,
  },
  description:
    "Натуральный мёд с собственной пасеки в Краснодарском крае: липовый, акациевый, гречишный и сосновый. Сезонный сбор, лабораторный контроль каждой партии, доставка по всей России.",
  keywords: [
    "мёд",
    "натуральный мёд",
    "пасека",
    "купить мёд",
    "мёд с доставкой",
  ],
  openGraph: {
    type: "website",
    locale: "ru_RU",
    url: "https://medovaya-sloboda.example",
    siteName: site.name,
    title: `${site.name} — натуральный мёд с собственной пасеки`,
    description:
      "Сезонный сбор, лабораторный контроль каждой партии, доставка по всей России.",
  },
  twitter: {
    card: "summary_large_image",
    title: `${site.name} — натуральный мёд с собственной пасеки`,
    description:
      "Сезонный сбор, лабораторный контроль каждой партии, доставка по всей России.",
  },
};

export const viewport: Viewport = {
  themeColor: "#f5b301",
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="ru" className={`${manrope.variable} ${unbounded.variable}`}>
      <body className="bg-cream font-sans text-bark-900 antialiased">
        <a href="#main-content" className="skip-link">
          Перейти к содержимому
        </a>
        {children}
      </body>
    </html>
  );
}

