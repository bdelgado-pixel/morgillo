"use client";
import { useEffect } from "react";
import Link from "next/link";

export default function LegacyCategoryRedirect({ category }: { category: string }) {
  const href = `/maquinaria/?categoria=${encodeURIComponent(category)}`;
  useEffect(()=>{window.location.replace(href);},[href]);
  return <main className="morgillo-container" style={{paddingBlock:80}}><h1>Maquinaria {category}</h1><p>Abriendo el catálogo…</p><Link href={href}>Ver equipos de esta categoría</Link></main>;
}
