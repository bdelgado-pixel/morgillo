"use client";
// Novedades en vivo: lee /api/content/ (mismo formato del build) para que promociones,
// noticias y eventos publicados en el CMS aparezcan SIN recompilar. Si el backend no
// responde, se queda con los datos estáticos de la compilación.
import { useEffect, useState } from "react";
import type { Article, Campaign, EventItem, ContentSnapshot } from "@/types/content";
import { publicBackendUrl } from "./static-runtime";

export type NovedadesData = {
  articles: Article[];
  events: EventItem[];
  campaigns: Campaign[];
  serverNow: string;
};

function abs(value: string | undefined, backend: string): string | undefined {
  return typeof value === "string" && value.startsWith("/cms-media/")
    ? `${backend}/api/media/${value.split("/")[2]}/`
    : value;
}

async function load(): Promise<NovedadesData | null> {
  try {
    const config = (await fetch("/morgillo-config.json", { cache: "no-store", credentials: "omit" })
      .then((r) => (r.ok ? r.json() : null))
      .catch(() => null)) as { backendUrl?: string } | null;
    const local = ["localhost", "127.0.0.1"].includes(location.hostname);
    const backend = publicBackendUrl(config?.backendUrl, local);
    if (!backend) return null;
    const data = await fetch(`${backend}/api/content/`, { cache: "no-store", credentials: "omit" })
      .then((r) => (r.ok ? (r.json() as Promise<ContentSnapshot>) : null))
      .catch(() => null);
    if (!data || !Array.isArray(data.articles) || !Array.isArray(data.events)) return null;
    const articles = data.articles
      .filter((a) => a.published)
      .map((a) => ({ ...a, image: abs(a.image, backend) }));
    const events = data.events
      .filter((e) => e.published)
      .map((e) => ({ ...e, image: abs(e.image, backend) }));
    const campaigns = Array.isArray(data.campaigns)
      ? data.campaigns
          .filter((c) => c.active)
          .map((c) => ({
            ...c,
            desktopImage: abs(c.desktopImage, backend) ?? c.desktopImage,
            mobileImage: abs(c.mobileImage, backend) ?? c.mobileImage,
          }))
      : [];
    return {
      articles,
      events,
      campaigns,
      serverNow: typeof data.serverNow === "string" ? data.serverNow : new Date().toISOString(),
    };
  } catch {
    return null;
  }
}

/** Datos en vivo (o el estático inicial mientras llega / si el backend falla). */
export function useLiveNovedades(initial: NovedadesData): NovedadesData {
  const [data, setData] = useState<NovedadesData>(initial);
  useEffect(() => {
    let alive = true;
    void load().then((live) => {
      if (alive && live) setData(live);
    });
    return () => {
      alive = false;
    };
  }, []);
  return data;
}
