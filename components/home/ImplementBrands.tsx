"use client";
import Link from "next/link";
import { useState } from "react";
import type { Brand } from "@/types/content";
import styles from "./WorkBrands.module.css";

// Muestra solo 2 marcas de implementos y despliega el resto con "Ver más".
// Marcas que van fijas arriba (en este orden); el resto queda bajo "Ver más".
const DESTACADAS = ["maschio-gaspardo", "inroda"];

export function ImplementBrands({ brands }: { brands: Brand[] }) {
  const [abierto, setAbierto] = useState(false);
  const orden = [...brands].sort((a, b) => {
    const ia = DESTACADAS.indexOf(a.id); const ib = DESTACADAS.indexOf(b.id);
    return (ia === -1 ? 99 : ia) - (ib === -1 ? 99 : ib);
  });
  const visibles = abierto ? orden : orden.slice(0, 2);
  return (
    <div className={styles.implementBrands}>
      {visibles.map(brand => (
        <Link key={brand.id} href={"/marcas/" + brand.id + "/"}>
          <strong>{brand.name}</strong><span>{brand.description}</span><b>Ver implementos →</b>
        </Link>
      ))}
      {brands.length > 2 && (
        <button type="button" className={styles.verMas} onClick={() => setAbierto(v => !v)}>
          {abierto ? "Ver menos marcas ↑" : "Ver más marcas (" + (brands.length - 2) + ") →"}
        </button>
      )}
    </div>
  );
}
