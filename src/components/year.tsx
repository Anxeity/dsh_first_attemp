"use client";

import { useEffect, useState } from "react";

/**
 * Год для копирайта. Считаем на клиенте: new Date() запрещено
 * на этапе статического пререндеринга (Next.js PPR).
 * Серверный рендер и первый клиентский рендер показывают fallback,
 * поэтому гидратации не «дёргает».
 */
export default function Year() {
  const [year, setYear] = useState(2026);

  useEffect(() => {
    setYear(new Date().getFullYear());
  }, []);

  return <>{year}</>;
}
