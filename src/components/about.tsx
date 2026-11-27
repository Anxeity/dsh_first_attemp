import { IconCheck } from "./icons";
import { ApiaryIllustration } from "./illustrations";

const facts = [
  "Пасека стоит вдали от трасс и полей с обработкой: 300 соток луга и леса",
  "Мёд не подогреваем и не фильтруем через вату — только срез, откачка и розлив",
  "Результаты лабораторных анализов присылаем каждому покупателю",
];

const stats = [
  { value: "150", label: "ульев на участке" },
  { value: "12 лет", label: "за пчёлами" },
  { value: "2 раза", label: "в год — сбор мёда" },
  { value: "0", label: "добавок в мёде" },
];

export default function About() {
  return (
    <section id="about" aria-labelledby="about-title" className="scroll-mt-24 py-16 md:py-24">
      <div className="mx-auto max-w-6xl px-4 sm:px-6">
        <div className="grid items-center gap-12 lg:grid-cols-2">
          <div>
            <h2
              id="about-title"
              className="font-display text-3xl font-bold tracking-tight sm:text-4xl"
            >
              Пасека — не бизнес-проект, а семья
            </h2>
            <p className="mt-5 text-lg leading-relaxed text-bark-700">
              Мы держим пасеку с 2014 года, и за это время привыкли к ней, как
              к члену семьи: знаем каждого роя, каждую борть и каждую соту
              луга, где пчёлы собирают нектар.
            </p>
            <ul className="mt-6 space-y-3">
              {facts.map((fact) => (
                <li key={fact} className="flex gap-3">
                  <IconCheck className="mt-0.5 h-5 w-5 shrink-0 text-honey-500" />
                  <span className="text-bark-800">{fact}</span>
                </li>
              ))}
            </ul>
          </div>
          <div>
            <ApiaryIllustration className="w-full" />
            <dl className="mt-8 grid grid-cols-2 gap-4">
              {stats.map((stat) => (
                <div
                  key={stat.label}
                  className="rounded-2xl border border-bark-900/10 bg-white/70 p-5 shadow-card"
                >
                  <dt className="font-display text-2xl font-bold text-honey-500">
                    {stat.value}
                  </dt>
                  <dd className="mt-1 text-sm text-bark-600">{stat.label}</dd>
                </div>
              ))}
            </dl>
          </div>
        </div>
      </div>
    </section>
  );
}
