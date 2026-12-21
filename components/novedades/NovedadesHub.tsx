"use client";

import Image from "next/image";
import Link from "next/link";
import { useMemo, useState } from "react";
import { ArrowUpRight, CalendarDays, MapPin } from "lucide-react";
import { useLiveNovedades, type NovedadesData } from "@/lib/live-novedades";
import styles from "./NovedadesHub.module.css";

type Kind = "promo" | "noticia" | "evento";
type Item = {
  key: string;
  kind: Kind;
  title: string;
  excerpt: string;
  image?: string;
  sort: number;
  dateLabel: string;
  href: string;
  external?: boolean;
  status?: string;
  place?: string;
};

const BADGE: Record<Kind, string> = { promo: "Promoción", noticia: "Noticia", evento: "Evento" };
const FILTERS: { id: "todo" | Kind; label: string }[] = [
  { id: "todo", label: "Todo" },
  { id: "promo", label: "Promociones" },
  { id: "noticia", label: "Noticias" },
  { id: "evento", label: "Eventos" },
];

function ms(value: string): number {
  const n = new Date(value).getTime();
  return Number.isFinite(n) ? n : 0;
}
function fmt(value: string): string {
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return "Actualidad";
  return new Intl.DateTimeFormat("es-PE", {
    day: "2-digit",
    month: "long",
    year: "numeric",
    timeZone: "America/Lima",
  }).format(d);
}

function Card({ item, featured }: { item: Item; featured?: boolean }) {
  const body = (
    <>
      <div className={styles.media}>
        {item.image ? (
          <Image
            src={item.image}
            alt={item.title}
            fill
            sizes={featured ? "(max-width: 900px) 100vw, 60vw" : "(max-width: 720px) 100vw, 33vw"}
          />
        ) : (
          <span className={styles.ph} aria-hidden="true">MRG</span>
        )}
        <span className={`${styles.badge} ${styles["b_" + item.kind]}`}>{BADGE[item.kind]}</span>
        {item.status && <span className={styles.status}>{item.status}</span>}
      </div>
      <div className={styles.body}>
        <div className={styles.meta}>
          <CalendarDays size={15} strokeWidth={1.8} aria-hidden="true" />
          <time>{item.dateLabel}</time>
          {item.place && (
            <>
              <MapPin size={15} strokeWidth={1.8} aria-hidden="true" />
              <span>{item.place}</span>
            </>
          )}
        </div>
        <h2>{item.title}</h2>
        {item.excerpt && <p>{item.excerpt}</p>}
        <span className={styles.link}>
          {item.kind === "promo" ? "Ver promoción" : "Ver más"}
          <ArrowUpRight size={16} strokeWidth={1.8} aria-hidden="true" />
        </span>
      </div>
    </>
  );
  const cls = featured ? styles.featured : styles.card;
  return item.external ? (
    <a className={cls} href={item.href} target="_blank" rel="noopener noreferrer">{body}</a>
  ) : (
    <Link className={cls} href={item.href}>{body}</Link>
  );
}

export default function NovedadesHub({ initial }: { initial: NovedadesData }) {
  const data = useLiveNovedades(initial);
  const [filter, setFilter] = useState<"todo" | Kind>("todo");
  const [clientNow] = useState(() => Date.now());
  const now = ms(data.serverNow) || clientNow;

  const items = useMemo<Item[]>(() => {
    const eventSlugs = new Set(data.events.map((e) => e.slug));
    const noticias: Item[] = data.articles
      .filter((a) => !eventSlugs.has(a.slug))
      .map((a) => ({
        key: "n-" + a.slug,
        kind: "noticia",
        title: a.title,
        excerpt: a.excerpt,
        image: a.image,
        sort: ms(a.publishedAt),
        dateLabel: fmt(a.publishedAt),
        href: `/novedades/${a.slug}`,
      }));
    const eventos: Item[] = data.events.map((e) => ({
      key: "e-" + e.slug,
      kind: "evento",
      title: e.title,
      excerpt: e.excerpt,
      image: e.image,
      sort: ms(e.start),
      dateLabel: fmt(e.start),
      href: `/eventos/${e.slug}`,
      place: e.place,
      status: ms(e.end) >= now ? "Próximo" : "Ya estuvimos",
    }));
    const promos: Item[] = data.campaigns.map((c) => ({
      key: "p-" + c.id,
      kind: "promo",
      title: c.title,
      excerpt: c.subtitle || c.description,
      image: c.desktopImage,
      sort: ms(c.start) || now,
      dateLabel: c.end ? "Vigente hasta " + fmt(c.end) : fmt(c.start),
      href: c.href || "#",
      external: /^https?:\/\//.test(c.href || ""),
      status: "Vigente",
    }));
    return [...promos, ...eventos, ...noticias].sort((a, b) => b.sort - a.sort);
  }, [data, now]);

  const shown = filter === "todo" ? items : items.filter((i) => i.kind === filter);
  const featured = shown[0];
  const rest = shown.slice(1);

  return (
    <>
      <header className={styles.head}>
        <p className={styles.eyebrow}>Actualidad Morgillo</p>
        <h1 className="mg-title">Novedades</h1>
        <p className={styles.sub}>Promociones, noticias y eventos de Morgillo.</p>
        <div className={styles.filters} role="group" aria-label="Filtrar novedades">
          {FILTERS.map((f) => (
            <button key={f.id} type="button" aria-pressed={filter === f.id} onClick={() => setFilter(f.id)}>
              {f.label}
            </button>
          ))}
        </div>
      </header>

      {shown.length === 0 ? (
        <p className={styles.empty}>Pronto compartiremos nuevas novedades.</p>
      ) : (
        <>
          {featured && <Card item={featured} featured />}
          {rest.length > 0 && (
            <div className={styles.grid}>
              {rest.map((i) => (
                <Card key={i.key} item={i} />
              ))}
            </div>
          )}
        </>
      )}
    </>
  );
}
