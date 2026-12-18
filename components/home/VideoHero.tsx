"use client";
import { useEffect, useRef, useState } from "react";
import { preload } from "react-dom";
import Link from "next/link";
import { Pause, Play } from "lucide-react";
import styles from "./VideoHero.module.css";
import QuoteButton from "@/components/catalog/QuoteButton";

type Slide = {
  id: "kubota" | "kobelco" | "bull";
  name: string;
  line: string;
  color: string;
  videoUrl?: string;
  posterUrl?: string;
  buttonText?: string;
  buttonHref?: string;
};

type CMSItem = {
  clave: string;
  titulo?: string;
  subtitulo?: string;
  texto?: string;
  miniaturaUrl?: string;
  videoUrl?: string;
  botonTexto?: string;
  botonEnlace?: string;
};

const originales: Slide[] = [
  { id:"kubota", name:"Kubota", line:"En el campo. Con tu trabajo.", color:"#ff7600" },
  { id:"kobelco", name:"Kobelco", line:"En la obra. Donde hace falta fuerza.", color:"#00c8c4" },
  { id:"bull", name:"BULL", line:"En cada terreno. Listos para trabajar.", color:"#f7ab00" },
];

const defaultMotto = "La fuerza que maximiza tu productividad";

function enlaceSeguro(valor: string | undefined, respaldo: string) {
  if (!valor) return respaldo;
  const link = valor.trim();
  if ((link.startsWith("/") && !link.startsWith("//")) || link.startsWith("https://")) return link;
  return respaldo;
}

async function urlBackend(signal: AbortSignal) {
  // En desarrollo se usa SIEMPRE Django de pruebas, nunca el hosting.
  if (["localhost", "127.0.0.1"].includes(window.location.hostname)) {
    return "http://127.0.0.1:8002";
  }
  try {
    const respuesta = await fetch("/morgillo-config.json", { cache: "no-store", signal });
    if (respuesta.ok) {
      const datos: { backendUrl?: unknown } = await respuesta.json();
      if (typeof datos.backendUrl === "string") {
        const url = new URL(datos.backendUrl);
        if (url.protocol === "https:") return url.origin;
      }
    }
  } catch {
    // Si falta la configuración usamos el dominio público conocido.
  }
  return "https://django.morgillo.pe";
}

export default function VideoHero() {
  const [slides, setSlides] = useState<Slide[]>(originales);
  const [motto, setMotto] = useState(defaultMotto);
  const [index, setIndex] = useState(0);
  const [paused, setPaused] = useState(true);
  const video = useRef<HTMLVideoElement>(null);

  useEffect(() => {
    const motion = window.matchMedia("(prefers-reduced-motion: reduce)");
    const frame = requestAnimationFrame(() => setPaused(motion.matches));
    const changed = () => setPaused(motion.matches);
    motion.addEventListener("change", changed);
    return () => { cancelAnimationFrame(frame); motion.removeEventListener("change", changed); };
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    async function cargarCMS() {
      const origen = await urlBackend(controller.signal);
      const respuesta = await fetch(`${origen}/api/paginas/?pagina=inicio`, {
        cache: "no-store", signal: controller.signal,
      });
      if (!respuesta.ok) return; // Conservar el diseño y contenido existente si el CMS falla.
      const datos: { items?: CMSItem[] } = await respuesta.json();
      if (!Array.isArray(datos.items)) return;
      const entradas = new Map(datos.items.map((item) => [item.clave, item]));
      setSlides(originales.map((base) => {
        const editado = entradas.get(`inicio-video-${base.id}`);
        if (!editado) return base;
        return {
          ...base,
          name: editado.titulo || base.name,
          line: editado.subtitulo || editado.texto || base.line,
          videoUrl: editado.videoUrl || undefined,
          posterUrl: editado.miniaturaUrl || undefined,
          buttonText: editado.botonTexto || undefined,
          buttonHref: enlaceSeguro(editado.botonEnlace, `/marcas/${base.id}/`),
        };
      }));
      const lema = entradas.get("inicio-lema");
      if (lema?.titulo) setMotto(lema.titulo);
    }
    cargarCMS().catch(() => {
      // Si Django está apagado, el hero original sigue funcionando.
    });
    return () => controller.abort();
  }, []);

  useEffect(() => {
    if (paused) { video.current?.pause(); return; }
    video.current?.play().catch(() => setPaused(true));
  }, [paused, index, slides]);

  const slide = slides[index];
  const src = slide.videoUrl || `/videos/${slide.id}-campo.mp4`;
  const poster = slide.posterUrl || `/videos/${slide.id}-poster.webp`;
  // The visible video poster is the homepage LCP resource; discover it in the head.
  preload(poster, { as: "image", fetchPriority: "high" });
  const href = slide.buttonHref || `/marcas/${slide.id}/`;
  return <section className={styles.hero} aria-label="Maquinaria Morgillo en acción">
    <video key={`${slide.id}-${src}`} ref={video} className={styles.video} src={src} poster={poster} muted playsInline preload="metadata" onEnded={() => setIndex((index+1)%slides.length)} aria-hidden="true" />
    <div className={styles.shade} />
    <div className={"morgillo-container " + styles.content}>
      <p className={styles.motto}>{motto}</p>
      <div className={styles.caption}>
        <h1>{slide.name}</h1><p>{slide.line}</p>
        <div className={styles.ctaRow}>
          <Link href={href} style={{background:slide.color}}>{slide.buttonText || `Ver equipos ${slide.name} →`}</Link>
          <QuoteButton maquina={slide.name} modelo="" variant="page" label="Cotizar" />
        </div>
      </div>
      <div className={styles.controls}>
        <div role="group" aria-label="Elegir marca">{slides.map((item,i) => <button type="button" key={item.id} aria-pressed={index === i} onClick={() => setIndex(i)}>{item.name}<span>{i === 0 ? "Campo" : "Construcción"}</span></button>)}</div>
        <button type="button" aria-label={paused ? "Reproducir videos" : "Pausar videos"} onClick={() => setPaused(!paused)}>{paused ? <Play /> : <Pause />}</button>
      </div>
    </div>
  </section>;
}
