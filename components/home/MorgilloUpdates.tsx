"use client";

import Image from "next/image";
import Link from "next/link";
import { useState } from "react";
import styles from "./MorgilloUpdates.module.css";

const stories = [
  { type: "Entregas", title: "Entrega de un tractor Kubota", image: "entrega-tractor-morgillo", href: "/#en-campo" },
  { type: "Entregas", title: "Entrega de una excavadora Kobelco", image: "entrega-excavadora-morgillo", href: "/#en-campo" },
  { type: "Ferias", title: "Así vivimos AgriExpo Perú 2026", image: "agriexpo", href: "/eventos/agriexpo-peru-2026/" },
];

export default function MorgilloUpdates() {
  const [filter, setFilter] = useState("Todo");
  const results = filter === "Todo" ? stories : stories.filter(story => story.type === filter);
  return (
    <section className={"morgillo-container " + styles.section} aria-labelledby="updates-title">
      <h1 id="updates-title">Morgillo en movimiento</h1>
      <div className={styles.filters} role="group" aria-label="Tipo de novedad">
        {["Todo", "Entregas", "Ferias"].map(type => (
          <button key={type} type="button" aria-pressed={type === filter} onClick={() => setFilter(type)}>{type}</button>
        ))}
      </div>
      <div className={styles.grid}>
        {results.map(story => (
          <Link key={story.title} href={story.href} className={styles.card}>
            <div className={styles.media}>
              {story.image ? <Image src={story.image === "agriexpo" ? "/videos/agriexpo-poster.webp" : "/images/company/" + story.image + ".webp"} alt="" fill sizes="(max-width: 650px) 100vw, 33vw" /> : <span>▶ Ver resumen de la feria</span>}
            </div>
            <div className={styles.copy}>
              <p>{story.type}</p><h2>{story.title}</h2>
            </div>
          </Link>
        ))}
      </div>
      <a className={styles.social} href="https://www.instagram.com/morgillomaquinaria/reels/" target="_blank" rel="noopener noreferrer">Más novedades en Instagram ↗</a>
    </section>
  );
}
