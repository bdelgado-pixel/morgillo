"use client";

import { productSlug } from "@/lib/product-display";
import { useState } from "react";
import Link from "next/link";
import type { Product } from "@/types/content";
import { normalize } from "@/lib/catalog";
import { whatsapp } from "@/data/site";
import styles from "./MachineryAdvisor.module.css";
import QuoteButton from "@/components/catalog/QuoteButton";

const tasks = {
  Campo: [
    { label: "Preparar el terreno", category: "implementos", terms: ["rotavator", "rastra"] },
    { label: "Sembrar", category: "implementos", terms: ["sembradora"] },
    { label: "Cosechar", category: "agricola", terms: ["cosechadora"] },
    { label: "Trabajar con tractor", category: "agricola", terms: ["tractor"] },
  ],
  Construcción: [
    { label: "Excavar", category: "construccion", terms: ["excavadora", "miniexcavadora"] },
    { label: "Cargar material", category: "construccion", terms: ["minicargador", "retroexcavadora"] },
    { label: "Excavar y cargar", category: "construccion", terms: ["retroexcavadora"] },
  ],
};

type ProductChoice = Pick<Product, "slug" | "name" | "category">;

export default function MachineryAdvisor({ products, salesPhone }: { products: ProductChoice[]; salesPhone: string }) {
  const [sector, setSector] = useState<keyof typeof tasks>("Campo");
  const [taskLabel, setTaskLabel] = useState("");
  const [zone, setZone] = useState("");
  const task = tasks[sector].find(choice => choice.label === taskLabel);
  const suggestions = task ? products.filter(product =>
    product.category === task.category &&
    task.terms.some(term => normalize(product.name).split(/[^a-z0-9]+/).includes(term)),
  ).slice(0, 2) : [];
  const message = [
    "Hola, quisiera asesoría para elegir maquinaria.",
    "Terreno: " + sector,
    "Trabajo: " + taskLabel,
    zone.trim() && "Zona: " + zone.trim(),
    suggestions.length && "Opciones que vi: " + suggestions.map(product => product.name).join(", "),
  ].filter(Boolean).join("\n");

  return (
    <section className={styles.section} aria-labelledby="advisor-title">
      <div className="morgillo-container">
        <h2 id="advisor-title">Tu máquina en 30 segundos</h2>
        <p>Cuéntanos qué vas a hacer y revisa las opciones del catálogo.</p>
        <div className={styles.grid}>
          <fieldset>
            <legend>1. ¿Dónde trabajas?</legend>
            {(Object.keys(tasks) as (keyof typeof tasks)[]).map(option => (
              <label key={option}><input type="radio" name="advisor-sector" checked={sector === option} onChange={() => { setSector(option); setTaskLabel(""); }} />{option}</label>
            ))}
          </fieldset>
          <fieldset>
            <legend>2. ¿Qué vas a hacer?</legend>
            {tasks[sector].map(option => (
              <label key={option.label}><input type="radio" name="advisor-task" checked={taskLabel === option.label} onChange={() => setTaskLabel(option.label)} />{option.label}</label>
            ))}
          </fieldset>
          <fieldset>
            <legend>3. ¿En qué zona?</legend>
            <label htmlFor="advisor-zone">Ciudad o región (opcional)</label>
            <input id="advisor-zone" maxLength={80} value={zone} onChange={event => setZone(event.target.value)} placeholder="Ej. Tarapoto" />
          </fieldset>
          <div className={styles.result}>
            <h3>Equipos para tu trabajo</h3>
            <div aria-live="polite">
              {!task ? <p>Elige el trabajo que quieres hacer.</p> : suggestions.length ? (
                <ul className={styles.suggestions}>{suggestions.map(product => <li key={product.slug}><Link href={"/maquinaria/" + productSlug(product.slug) + "/"}>{product.name} →</Link><QuoteButton maquina={product.name} modelo="" variant="card" label="Pedir cotización" /></li>)}</ul>
              ) : <><p>Te ayudamos a revisar las opciones disponibles.</p><QuoteButton maquina={taskLabel ? sector + " · " + taskLabel : sector} modelo="" variant="card" label="Pedir cotización" /></>}
            </div>
            {task && salesPhone && <a className={styles.whatsapp} href={whatsapp(message, salesPhone)} target="_blank" rel="noopener noreferrer">Consultar por WhatsApp</a>}
          </div>
        </div>
      </div>
    </section>
  );
}
