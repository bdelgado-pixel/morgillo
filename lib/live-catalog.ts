"use client";
// Catálogo en vivo: lee /api/content/ del backend (mismo formato que el build) para que
// los productos publicados/activados en el CMS aparezcan sin recompilar. Degrada con gracia:
// si el backend no responde, se queda con los datos estáticos de la compilación.
import { useEffect, useState } from "react";
import type { Brand, CategoryItem, ContentSnapshot, Product } from "@/types/content";
import { publicBackendUrl } from "./static-runtime";

export type LiveCatalog = { products: Product[]; brands: Brand[]; categories: CategoryItem[] };
type FullCatalog = LiveCatalog & { site: ContentSnapshot["site"] };

let cache: FullCatalog | null = null;
let inflight: Promise<FullCatalog | null> | null = null;

function toAbsolute(value: string, backend: string): string {
  return typeof value === "string" && value.startsWith("/cms-media/")
    ? `${backend}/api/media/${value.split("/")[2]}/`
    : value;
}

async function load(): Promise<FullCatalog | null> {
  try {
    const config = (await fetch("/morgillo-config.json", { cache: "no-store", credentials: "omit" })
      .then((r) => (r.ok ? r.json() : null))
      .catch(() => null)) as { backendUrl?: string } | null;
    const local = ["localhost", "127.0.0.1"].includes(location.hostname);
    const backend = publicBackendUrl(config?.backendUrl, local);
    if (!backend) return null;
    const data = (await fetch(`${backend}/api/content/`, { cache: "no-store", credentials: "omit" })
      .then((r) => (r.ok ? (r.json() as Promise<ContentSnapshot>) : null))
      .catch(() => null));
    if (!data || !Array.isArray(data.products) || !Array.isArray(data.brands) || !Array.isArray(data.categories)) return null;
    const products = data.products.map((p) => ({ ...p, images: p.images.map((im) => ({ ...im, url: toAbsolute(im.url, backend) })) }));
    const brands = data.brands.map((b) => ({ ...b, image: toAbsolute(b.image, backend) }));
    const categories = data.categories.map((c) => ({ ...c, image: toAbsolute(c.image, backend) }));
    return { products, brands, categories, site: data.site };
  } catch {
    return null;
  }
}

export function fetchLiveCatalog(): Promise<FullCatalog | null> {
  if (cache) return Promise.resolve(cache);
  if (!inflight) {
    inflight = load().then((r) => {
      if (r) cache = r;
      inflight = null;
      return r;
    });
  }
  return inflight;
}

/** Devuelve el catálogo en vivo (o el estático inicial mientras llega / si el backend falla). */
export function useLiveCatalog(initial: LiveCatalog): LiveCatalog {
  const [data, setData] = useState<LiveCatalog>(initial);
  useEffect(() => {
    let alive = true;
    void fetchLiveCatalog().then((live) => {
      if (alive && live && live.products.length) setData({ products: live.products, brands: live.brands, categories: live.categories });
    });
    return () => { alive = false; };
  }, []);
  return data;
}

/** Busca un producto por slug en el catálogo en vivo (para fichas de equipos recién agregados). */
export async function findLiveProduct(slug: string): Promise<(FullCatalog & { product: Product }) | null> {
  const live = await fetchLiveCatalog();
  if (!live) return null;
  const want = slug.toLowerCase();
  const product = live.products.find((p) => p.slug.toLowerCase() === want);
  return product ? { ...live, product } : null;
}
