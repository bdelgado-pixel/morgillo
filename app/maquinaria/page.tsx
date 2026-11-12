import { Suspense } from "react";
import { getContent } from "@/lib/content";
import { getContactNumbers } from "@/lib/contact";
import Catalog from "@/components/catalog/Catalog";
export const metadata={title:"Catálogo de maquinaria | Morgillo",alternates:{canonical:"/maquinaria"}};
export default async function MachineryPage(){
 const data=await getContent();
 return <main><header className="mg-band"><div className="morgillo-container"><h1 className="mg-title">Catálogo de maquinaria</h1><p>Encuentra equipos para el campo, la construcción y la preparación del suelo.</p></div></header><Suspense fallback={<p className="morgillo-container">Cargando catálogo…</p>}><Catalog products={data.products} brands={data.brands} categories={data.categories} salesPhone={getContactNumbers(data.site).ventas}/></Suspense></main>;
}
