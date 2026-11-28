"use client";
import { useSyncExternalStore } from "react";

/** Equipos elegidos para comparar (hasta 3), guardados en el navegador del visitante. */
const KEY = "mg-comparar";
const EVENT = "mg-comparar";
export const MAX_COMPARE = 3;
const EMPTY: string[] = [];
let cache: { raw: string | null; ids: string[] } = { raw: null, ids: EMPTY };

function read(): string[] {
  try {
    const raw = window.localStorage.getItem(KEY);
    if (raw === cache.raw) return cache.ids;
    const ids = raw ? (JSON.parse(raw) as unknown[]).filter((x): x is string => typeof x === "string").slice(0, MAX_COMPARE) : EMPTY;
    cache = { raw, ids };
    return ids;
  } catch {
    return EMPTY;
  }
}

function write(ids: string[]) {
  try { window.localStorage.setItem(KEY, JSON.stringify(ids.slice(-MAX_COMPARE))); } catch { /* modo privado: no se guarda */ }
  window.dispatchEvent(new Event(EVENT));
}

function subscribe(fn: () => void) {
  window.addEventListener(EVENT, fn);
  window.addEventListener("storage", fn);
  return () => { window.removeEventListener(EVENT, fn); window.removeEventListener("storage", fn); };
}

export function useCompare() {
  const ids = useSyncExternalStore(subscribe, read, () => EMPTY);
  return {
    ids,
    has: (id: string) => ids.includes(id),
    toggle: (id: string) => write(ids.includes(id) ? ids.filter(x => x !== id) : [...ids, id]),
    remove: (id: string) => write(ids.filter(x => x !== id)),
    clear: () => write([]),
  };
}
