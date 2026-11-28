"use client";
import Image from "next/image";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { X } from "lucide-react";
import { useCompare } from "@/lib/compare";
import styles from "./Compare.module.css";

export type CompareItem = { id: string; name: string; image?: string };

/** Barra inferior con los equipos elegidos para comparar. */
export default function CompareBar({ items }: { items: CompareItem[] }) {
  const { ids, remove, clear } = useCompare();
  const path = usePathname();
  const chosen = ids.map(id => items.find(item => item.id === id)).filter((x): x is CompareItem => Boolean(x));
  if (!chosen.length || path?.startsWith("/comparar")) return null;
  return (
    <aside className={styles.bar} aria-label="Equipos para comparar">
      <div className={styles.barItems}>
        {chosen.map(item => (
          <div key={item.id} className={styles.barItem}>
            {item.image ? <Image src={item.image} alt="" width={44} height={34} className={styles.barThumb} /> : <span className={styles.barThumb} />}
            <span>{item.name}</span>
            <button type="button" onClick={() => remove(item.id)} aria-label={`Quitar ${item.name}`}><X size={14} /></button>
          </div>
        ))}
      </div>
      <div className={styles.barActions}>
        <button type="button" className={styles.clear} onClick={clear}>Limpiar</button>
        {chosen.length >= 2 ? <Link href="/comparar/" className="button button-red">Comparar {chosen.length} equipos →</Link>
          : <span className={styles.hint}>Elige otro equipo para comparar</span>}
      </div>
    </aside>
  );
}
