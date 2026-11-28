"use client";
import { Check, GitCompareArrows } from "lucide-react";
import { MAX_COMPARE, useCompare } from "@/lib/compare";
import styles from "./Compare.module.css";

export default function CompareButton({ productId, productName, variant = "card" }: { productId: string; productName: string; variant?: "card" | "page" }) {
  const { has, toggle, ids } = useCompare();
  const active = has(productId);
  const full = !active && ids.length >= MAX_COMPARE;
  return (
    <button type="button" onClick={() => toggle(productId)} aria-pressed={active}
      className={`${styles.toggle} ${variant === "page" ? styles.togglePage : ""} ${active ? styles.toggleActive : ""}`}
      aria-label={active ? `Quitar ${productName} de la comparación` : `Agregar ${productName} a la comparación`}
      title={full ? "Se reemplazará el primer equipo elegido (máximo 3)" : undefined}>
      {active ? <Check size={16} aria-hidden="true" /> : <GitCompareArrows size={16} aria-hidden="true" />}
      {active ? "En comparación" : "Comparar"}
    </button>
  );
}
