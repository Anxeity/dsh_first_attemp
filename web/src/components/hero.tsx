import { IconArrowRight, IconDrop } from "./icons";
import { HeroIllustration } from "./illustrations";

const stats = [
  { value: "12 лет", label: "держим пасеку" },
  { value: "1 500+", label: "заказов клиентов" },
  { value: "100 %", label: "натуральный состав" },
];

export default function Hero() {
  return (
    <section id="top" aria-labelledby="hero-title" className="hex-pattern relative overflow-hidden">
      <div className="mx-auto grid max-w-6xl items-center gap-10 px-4 py-14 sm:px-6 md:grid-cols-[1.1fr_0.9fr] md:py-24">
        <div className="animate-fade-up">
          <p className="inline-flex items-center gap-2 rounded-full bg-honey-100 px-4 py-1.5 text-sm font-medium text-bark-700 ring-1 ring-honey-400/40">
            <IconDrop className="h-4 w-4 text-honey-500" />
            Своя пасека · сезонный сбор
          </p>
          <h1
            id="hero-title"
            className="mt-6 font-display text-4xl leading-[1.1] font-bold tracking-tight sm:text-5xl"
          >
            Мёд с нашей пасеки —{" "}
            <span className="text-honey-500">без спешки и добавок</span>
          </h1>
          <p className="mt-5 max-w-xl text-lg leading-relaxed text-bark-700">
            150 ульев на собственном участке в Краснодарском крае. Откачиваем мёд
            раз в сезон, проверяем каждую партию в лаборатории и отправляем
            заказ в тот же день.
          </p>
          <div className="mt-8 flex flex-wrap gap-4">
            <a href="#order" className="btn-primary">
              Заказать мёд
              <IconArrowRight className="h-4 w-4" />
            </a>
            <a href="#honey" className="btn-ghost">
              Смотреть сорта
            </a>
          </div>
          <dl className="mt-10 grid max-w-md grid-cols-3 gap-4">
            {stats.map((stat) => (
              <div key={stat.value}>
                <dt className="font-display text-xl font-bold text-bark-900 sm:text-2xl">
                  {stat.value}
                </dt>
                <dd className="mt-1 text-sm text-bark-600">{stat.label}</dd>
              </div>
            ))}
          </dl>
        </div>
        <HeroIllustration className="mx-auto w-full max-w-sm" />
      </div>
    </section>
  );
}
