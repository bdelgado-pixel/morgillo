import { productSlug, productApplication, displaySpecification } from "@/lib/product-display";
import LegacyProductRedirect from "@/components/catalog/LegacyProductRedirect";
import Link from "next/link";
import { notFound } from "next/navigation";
import { getContent } from "@/lib/content";
import Gallery from "@/components/catalog/Gallery";
import ProductCard from "@/components/catalog/ProductCard";
import LegacyCategoryRedirect from "@/components/catalog/LegacyCategoryRedirect";
import { getContactNumbers } from "@/lib/contact";
import { productInquiry } from "@/lib/catalog";
import { whatsapp } from "@/data/site";
import CompareButton from "@/components/catalog/CompareButton";
import QuoteButton from "@/components/catalog/QuoteButton";
import { productVideos } from "@/data/product-videos";
import styles from "./page.module.css";
import StructuredData from "@/components/StructuredData";
import { breadcrumbData } from "@/lib/structured-data";
type Props={params:Promise<{slug:string}>};
export async function generateMetadata({params}:Props){
  const {slug}=await params;
  const product=(await getContent()).products.find(item=>productSlug(item.slug)===productSlug(slug));
  const canonical = "/maquinaria/" + productSlug(slug) + "/";
  if (!product) return { title: "Maquinaria | Morgillo", alternates: { canonical } };
  const power = product.specifications.find(spec =>
    /^potencia.*motor/i.test(spec.label) && spec.unit?.trim().toUpperCase() === "HP"
  );
  const hp = power && !/\bHP\b/i.test(product.name) && /^\d+([.,]\d+)?$/.test(power.value)
    ? ` de ${power.value} HP` : "";
  const equipment = product.name + hp;
  return {
    title: `${equipment} en Perú | Morgillo`,
    description: `Cotiza el equipo ${equipment} en Perú con Morgillo. Revisa las especificaciones y consulta precio y disponibilidad para tu zona por WhatsApp.`,
    alternates: { canonical },
  };
}
export default async function ProductPage({params}:Props){
  const {slug}=await params;
  const data=await getContent();
  if(data.categories.some(category=>category.id===slug)) return <LegacyCategoryRedirect category={slug}/>;
  if (productSlug(slug)!==slug) return <LegacyProductRedirect slug={productSlug(slug)}/>;
  const product=data.products.find(item=>productSlug(item.slug)===productSlug(slug));
  if(!product) notFound();
  const phone=getContactNumbers(data.site).ventas;
  const related=data.products.filter(item=>item.id!==product.id && (product.name.toLowerCase().includes("tractor") ? item.category==="implementos" : item.brandId===product.brandId)).slice(0,3);
  const accionVideo=productVideos[productSlug(product.slug)];
  return <main className="mg-page morgillo-container">
    <StructuredData data={breadcrumbData(data.site.url, [
      { name: "Catálogo", path: "/maquinaria/" },
      { name: data.brands.find(brand => brand.id === product.brandId)?.name || product.brandId.replaceAll("-", " "), path: `/marcas/${product.brandId}/` },
      { name: product.name, path: `/maquinaria/${productSlug(product.slug)}/` },
    ])} />
    <nav className="mg-tabs" aria-label="Ruta de navegación"><Link href="/maquinaria/">Catálogo</Link><Link href={"/marcas/"+product.brandId+"/"}>{product.brandId.replaceAll("-"," ")}</Link></nav>
    <section className={styles.summary} aria-labelledby="equipment-title">
      <div><Gallery images={product.images} video={accionVideo}/></div>
      <div>
        <p>{product.category==="agricola" ? "Campo" : product.category==="construccion" ? "Construcción" : "Implementos"}</p>
        <h1 id="equipment-title" className="mg-title">{product.name}</h1>
        <p className={styles.description}>{productApplication(product)}</p>
        <dl className={styles.specGrid}>{product.specifications.map(displaySpecification).map((spec,index)=><div key={index}><dt>{spec.label}</dt><dd>{spec.value} {spec.unit}</dd></div>)}</dl>
        <div style={{display:"flex",flexWrap:"wrap",gap:10}}><QuoteButton maquina={product.name} modelo={product.model || ""} variant="page"/><a className="button button-red" href={whatsapp(productInquiry(product),phone)} target="_blank" rel="noopener noreferrer">Consultar este equipo →</a><CompareButton productId={product.id} productName={product.name} variant="page"/></div>
        <div className={styles.documents}>{product.documents.filter(doc=>doc.kind==="pdf").map(doc=><a key={doc.id} href={doc.url} target="_blank" rel="noopener noreferrer">Descargar ficha técnica (PDF) ↗</a>)}</div>
      </div>
    </section>
    {related.length>0 && <section style={{marginTop:50}} aria-labelledby="related-title">
      <h2 id="related-title" className="mg-title">{product.name.toLowerCase().includes("tractor") ? "Tu tractor, listo para el trabajo" : "Otros equipos para tu proyecto"}</h2>
      {product.name.toLowerCase().includes("tractor") && <p>Consulta la compatibilidad del implemento con tu tractor y el trabajo que necesitas realizar.</p>}
      <div className="mg-grid">{related.map(item=><ProductCard key={item.id} product={item} salesPhone={phone}/>)}</div>
    </section>}
  </main>;
}
export const dynamicParams=false;
export async function generateStaticParams(){const data=await getContent();return [...data.products.flatMap(item=>productSlug(item.slug)===item.slug ? [{slug:item.slug}] : [{slug:item.slug},{slug:productSlug(item.slug)}]),...data.categories.map(item=>({slug:item.id}))];}
