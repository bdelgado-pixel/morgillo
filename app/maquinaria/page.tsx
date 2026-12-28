import { Suspense } from "react";
import { getContent } from "@/lib/content";
import { getContactNumbers } from "@/lib/contact";
import Catalog from "@/components/catalog/Catalog";
export async function generateMetadata() {
 const { site } = await getContent();
 return {
  title: `Maquinaria agrícola y de construcción en Perú | ${site.name}`,
  description: "Explora maquinaria agrícola, construcción e implementos. Compara equipos, revisa fichas técnicas y solicita tu cotización en línea o por WhatsApp.",
  alternates: { canonical: "/maquinaria/" },
 };
}
export default async function MachineryPage(){
 const data=await getContent();
 return <main><header className="mg-band"><div className="morgillo-container"><h1 className="mg-title">Catálogo de maquinaria</h1><p>Encuentra equipos para el campo, la construcción y la preparación del suelo.</p></div></header><Suspense fallback={<p className="morgillo-container">Cargando catálogo…</p>}><Catalog products={data.products} brands={data.brands} categories={data.categories} salesPhone={getContactNumbers(data.site).ventas}/></Suspense></main>;
}
