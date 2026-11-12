"use client";
import { useEffect } from "react";
import Link from "next/link";
export default function LegacyProductRedirect({slug}:{slug:string}) {
 const href="/maquinaria/"+slug+"/";
 useEffect(()=>{window.location.replace(href+window.location.search+window.location.hash);},[href]);
 return <main className="morgillo-container mg-page"><h1>Consulta este equipo</h1><Link href={href}>Ir a la ficha de maquinaria →</Link></main>;
}
