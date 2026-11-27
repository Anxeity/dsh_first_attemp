"use client";

import { useSyncExternalStore } from "react";

// Год копирайта читается на клиенте.
// useSyncExternalStore позволяет избежать и «нестабильного new Date()»
// при статическом пререндеринге (Next.js PPR), и setState внутри эффекта
// (eslint react-hooks).
const subscribe = () => () => {};

export default function Year() {
  const year = useSyncExternalStore(
    subscribe,
    () => new Date().getFullYear(), // браузер
    () => 2026, // снапшот для пререндера/гидратации (без рассинхрона)
  );
  return <>{year}</>;
}
