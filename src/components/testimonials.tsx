import { testimonials } from "@/lib/content";
import { IconStar } from "./icons";

export default function Testimonials() {
  return (
    <section
      id="reviews"
      aria-labelledby="reviews-title"
      className="scroll-mt-24 bg-white/60 py-16 md:py-24"
    >
      <div className="mx-auto max-w-6xl px-4 sm:px-6">
        <h2
          id="reviews-title"
          className="font-display text-3xl font-bold tracking-tight sm:text-4xl"
        >
          Отзывы покупателей
        </h2>
        <ul className="mt-10 grid gap-6 md:grid-cols-3">
          {testimonials.map((testimonial) => (
            <li
              key={testimonial.name}
              className="flex flex-col rounded-2xl border border-bark-900/10 bg-cream p-6 shadow-card"
            >
              <div className="flex gap-1" role="img" aria-label="Оценка: 5 из 5">
                {Array.from({ length: 5 }, (_, i) => (
                  <IconStar key={i} className="h-4 w-4 fill-honey-400 stroke-honey-400" />
                ))}
              </div>
              <blockquote className="mt-4 flex-1 leading-relaxed text-bark-800">
                «{testimonial.text}»
              </blockquote>
              <footer className="mt-4 text-sm text-bark-600">
                <span className="font-semibold text-bark-800">{testimonial.name}</span>
                {" · "}
                {testimonial.city}
              </footer>
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}
