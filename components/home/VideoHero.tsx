"use client";
import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { Pause, Play } from "lucide-react";
import styles from "./VideoHero.module.css";

const slides = [
  { id:"kubota", name:"Kubota", line:"En el campo. Con tu trabajo.", color:"#ff7600" },
  { id:"kobelco", name:"Kobelco", line:"En la obra. Donde hace falta fuerza.", color:"#00c8c4" },
  { id:"bull", name:"BULL", line:"En cada terreno. Listos para trabajar.", color:"#f7ab00" },
];
export default function VideoHero() {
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
    if (paused) { video.current?.pause(); return; }
    video.current?.play().catch(() => setPaused(true));
  }, [paused,index]);
  const slide = slides[index];
  return <section className={styles.hero} aria-label="Maquinaria Morgillo en acción">
    <video key={slide.id} ref={video} className={styles.video} src={"/videos/" + slide.id + "-campo.mp4"} poster={"/videos/" + slide.id + "-poster.webp"} muted playsInline preload="metadata" onEnded={() => setIndex((index+1)%slides.length)} aria-hidden="true" />
    <div className={styles.shade} />
    <div className={"morgillo-container " + styles.content}>
      <p className={styles.motto}>La fuerza que maximiza tu productividad</p>
      <div className={styles.caption}>
        <h1>{slide.name}</h1><p>{slide.line}</p>
        <Link href={"/marcas/" + slide.id + "/"} style={{background:slide.color}}>Ver equipos {slide.name} →</Link>
      </div>
      <div className={styles.controls}>
        <div role="group" aria-label="Elegir marca">{slides.map((item,i) => <button type="button" key={item.id} aria-pressed={index === i} onClick={() => setIndex(i)}>{item.name}<span>{i === 0 ? "Campo" : "Construcción"}</span></button>)}</div>
        <button type="button" aria-label={paused ? "Reproducir videos" : "Pausar videos"} onClick={() => setPaused(!paused)}>{paused ? <Play /> : <Pause />}</button>
      </div>
    </div>
  </section>;
}
