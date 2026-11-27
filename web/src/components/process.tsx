import { processSteps } from "@/lib/content";

export default function Process() {
  return (
    <section aria-labelledby="process-title" className="scroll-mt-24 py-16 md:py-24">
      <div className="mx-auto max-w-6xl px-4 sm:px-6">
        <h2
          id="process-title"
          className="font-display text-3xl font-bold tracking-tight sm:text-4xl"
        >
          Как рождается банка мёда
        </h2>
        <ol className="mt-10 grid gap-8 sm:grid-cols-2 lg:grid-cols-4">
          {processSteps.map((step, index) => (
            <li key={step.title} className="relative">
              <span
                className="flex h-12 w-12 items-center justify-center rounded-full bg-honey-400 font-display text-lg font-bold text-bark-900"
                aria-hidden="true"
              >
                {index + 1}
              </span>
              <h3 className="mt-4 text-lg font-semibold">{step.title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-bark-700">{step.text}</p>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}
