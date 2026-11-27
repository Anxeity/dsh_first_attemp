import About from "@/components/about";
import ChatWidget from "@/components/chat-widget";
import Benefits from "@/components/benefits";
import Faq from "@/components/faq";
import Footer from "@/components/footer";
import Header from "@/components/header";
import Hero from "@/components/hero";
import OrderForm from "@/components/order-form";
import Products from "@/components/products";
import Process from "@/components/process";
import Testimonials from "@/components/testimonials";
import { faqItems, honeys } from "@/lib/content";
import { site } from "@/lib/site";

const jsonLd = [
  {
    "@context": "https://schema.org",
    "@type": "Farm",
    "@id": "https://medovaya-sloboda.example/#farm",
    name: site.name,
    description:
      "Собственная пасека: сезонный сбор мёда, лабораторный контроль, розлив в стекло.",
    telephone: "+79000000000",
    address: {
      "@type": "PostalAddress",
      addressLocality: "ст. Свободная",
      addressRegion: "Краснодарский край",
      addressCountry: "RU",
    },
    openingHours: "Mo-Su 09:00-19:00",
    priceRange: "420-1050 ₽",
  },
  {
    "@context": "https://schema.org",
    "@type": "Product",
    name: "Натуральный мёд (липовый, акациевый, гречишный, сосновый)",
    description:
      "Мёд с собственной пасеки в Краснодарском крае. Стеклянные банки 500 г и 1 кг.",
    brand: { "@type": "Brand", name: site.name },
    offers: {
      "@type": "AggregateOffer",
      priceCurrency: "RUB",
      lowPrice: "420",
      highPrice: "1050",
      offerCount: String(honeys.length * 2),
      availability: "https://schema.org/InStock",
    },
  },
  {
    "@context": "https://schema.org",
    "@type": "FAQPage",
    mainEntity: faqItems.map((item) => ({
      "@type": "Question",
      name: item.q,
      acceptedAnswer: { "@type": "Answer", text: item.a },
    })),
  },
];

export default function Home() {
  return (
    <>
      <Header />
      <main id="main-content">
        <Hero />
        <About />
        <Products />
        <Benefits />
        <Process />
        <Testimonials />
        <Faq />
        <OrderForm />
      </main>
      <Footer />
      <ChatWidget />
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }}
      />
    </>
  );
}
