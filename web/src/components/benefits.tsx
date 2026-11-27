import { benefits } from "@/lib/content";

export default function Benefits() {
  return (
    <section aria-labelledby="benefits-title" className="py-16 md:py-24">
      <div className="mx-auto max-w-6xl px-4 sm:px-6">
        <h2
          id="benefits-title"
          className="font-display text-3xl font-bold tracking-tight sm:text-4xl"
        >
          Почему нам доверяют
        </h2>
        <ul className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {benefits.map((benefit) => {
            const BenefitIcon = benefit.icon;
            return (
              <li
                key={benefit.title}
                className="rounded-2xl border border-bark-900/10 bg-white/70 p-6 shadow-card"
              >
                <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-honey-100 text-honey-600">
                  <BenefitIcon className="h-5 w-5" />
                </span>
                <h3 className="mt-4 text-lg font-semibold">{benefit.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-bark-700">{benefit.text}</p>
              </li>
            );
          })}
        </ul>
      </div>
    </section>
  );
}
