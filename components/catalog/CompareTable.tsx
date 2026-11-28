"use client";
import Image from "next/image";
import Link from "next/link";
import { X } from "lucide-react";
import type { Product } from "@/types/content";
import { useCompare } from "@/lib/compare";
import { productInquiry } from "@/lib/catalog";
import { displaySpecification, productSlug } from "@/lib/product-display";
import { whatsapp } from "@/data/site";
import styles from "./Compare.module.css";

/** Tabla lado a lado: todas las especificaciones de los equipos elegidos (las que no tiene uno salen con —). */
export default function CompareTable({ products, salesPhone }: { products: Product[]; salesPhone?: string }) {
  const { ids, remove } = useCompare();
  const chosen = ids.map(id => products.find(p => p.id === id)).filter((x): x is Product => Boolean(x));
  if (chosen.length < 2) {
    return (
      <div className={styles.empty}>
        <p>Elige 2 o 3 equipos con el botón <strong>Comparar</strong> del catálogo o de cada ficha.</p>
        <Link href="/maquinaria/" className="button button-red">Ir al catálogo →</Link>
      </div>
    );
  }
  const labels = Array.from(new Set(chosen.flatMap(p => p.specifications.map(s => s.label))));
  return (
    <>
      <div className={styles.tableWrap}>
        <table className={styles.table}>
          <thead>
            <tr>
              <th scope="col"><span className={styles.srOnly}>Característica</span></th>
              {chosen.map(p => (
                <th key={p.id} scope="col">
                  <button type="button" className={styles.remove} onClick={() => remove(p.id)} aria-label={`Quitar ${p.name}`}><X size={16} /></button>
                  <div className={styles.thumb}>{p.images[0] && <Image src={p.images[0].url} alt={p.images[0].alt || p.name} fill sizes="200px" style={{ objectFit: "contain" }} />}</div>
                  <Link href={`/maquinaria/${productSlug(p.slug)}/`} className={styles.name}>{p.name}</Link>
                  <span className={styles.brand}>{p.brandId.toUpperCase()}</span>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {labels.map(label => (
              <tr key={label}>
                <th scope="row">{label}</th>
                {chosen.map(p => {
                  const s = p.specifications.find(x => x.label === label);
                  const d = s ? displaySpecification(s) : null;
                  return <td key={p.id}>{d ? `${d.value}${d.unit ? ` ${d.unit}` : ""}` : "—"}</td>;
                })}
              </tr>
            ))}
            {!labels.length && <tr><td colSpan={chosen.length + 1}>Estos equipos aún no tienen la tabla de especificaciones cargada. Revisa la ficha de cada uno.</td></tr>}
            <tr className={styles.ctaRow}>
              <th scope="row">¿Te interesa?</th>
              {chosen.map(p => (
                <td key={p.id}>
                  <a className="button button-red" href={whatsapp(productInquiry(p), salesPhone)} target="_blank" rel="noopener noreferrer">Cotizar</a>
                </td>
              ))}
            </tr>
          </tbody>
        </table>
      </div>
      <p className={styles.note}>¿No sabes cuál elegir? Escríbenos por WhatsApp y un asesor te recomienda el ideal para tu trabajo.</p>
    </>
  );
}
