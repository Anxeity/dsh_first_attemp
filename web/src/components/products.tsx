import { honeys } from "@/lib/content";

export default function Products() {
  return (
    <section
      id="honey"
      aria-labelledby="honey-title"
      className="scroll-mt-24 bg-white/60 py-16 md:py-24"
    >
      <div className="mx-auto max-w-6xl px-4 sm:px-6">
        <h2
          id="honey-title"
          className="font-display text-3xl font-bold tracking-tight sm:text-4xl"
        >
          Наш мёд
        </h2>
        <p className="mt-4 max-w-2xl text-lg text-bark-700">
          Четыре сорта — один стандарт: сезонный сбор, лабораторный контроль и
          розлив в стеклянные банки объёмом 500 г и 1 кг.
        </p>
        <ul className="mt-10 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {honeys.map((honey) => (
            <li
              key={honey.id}
              className="flex flex-col rounded-2xl border border-bark-900/10 bg-cream p-6 shadow-card"
            >
              <div className="flex items-center justify-between">
                <span
                  className="h-10 w-10 rounded-full ring-2 ring-bark-900/10 ring-offset-2 ring-offset-cream"
                  style={{ backgroundColor: honey.color }}
                  aria-hidden="true"
                />
                {honey.badge && (
                  <span className="rounded-full bg-honey-400 px-3 py-1 text-xs font-bold text-bark-900">
                    {honey.badge}
                  </span>
                )}
              </div>
              <h3 className="mt-4 font-display text-xl font-semibold">{honey.name}</h3>
              <p className="mt-1 text-sm text-bark-600">{honey.origin}</p>
              <p className="mt-3 flex-1 text-sm leading-relaxed text-bark-700">
                {honey.description}
              </p>
              <dl className="mt-4 space-y-1.5 border-t border-dashed border-bark-900/20 pt-4 text-sm">
                <div className="flex items-center justify-between">
                  <dt className="text-bark-600">500 г</dt>
                  <dd className="font-semibold text-bark-900">{honey.price500} ₽</dd>
                </div>
                <div className="flex items-center justify-between">
                  <dt className="text-bark-600">1 кг</dt>
                  <dd className="font-semibold text-bark-900">{honey.price1000} ₽</dd>
                </div>
              </dl>
              <a href="#order" className="btn-primary mt-5 w-full">
                Заказать
              </a>
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}
