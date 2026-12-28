import Image from "next/image";
import Link from "next/link";
import { notFound } from "next/navigation";
import { getContent, getBrands } from "@/lib/content";
import BrandEquipment from "@/components/catalog/BrandEquipment";
import { getContactNumbers } from "@/lib/contact";
import { compareProducts } from "@/lib/catalog";
import styles from "./page.module.css";
import StructuredData from "@/components/StructuredData";
import { breadcrumbData } from "@/lib/structured-data";
type Props = { params:Promise<{slug:string}> };
export async function generateMetadata({params}:Props) {
  const {slug} = await params;
  const brand=(await getBrands()).find(item=>item.id===slug);
  const categories: Record<string, string> = {
    kubota: "Tractores y cosechadoras",
    kobelco: "Excavadoras y miniexcavadoras",
    bull: "Retroexcavadoras y minicargadores",
  };
  const name = brand?.name || "Marca";
  const label = categories[slug];
  const title = label ? `${label} ${name} en Perú` : name;
  return {
    title: title + " | Morgillo",
    description: label
      ? `${title}. Compara modelos, revisa sus fichas técnicas y solicita una cotización por WhatsApp a Morgillo para tu zona.`
      : brand?.description,
    alternates: { canonical: "/marcas/" + slug + "/" },
  };
}
export default async function BrandPage({params}:Props) {
  const {slug}=await params;
  const content=await getContent();
  const brand=content.brands.find(item=>item.id===slug);
  if(!brand) notFound();
  const products=content.products.filter(product=>product.brandId===slug).sort(compareProducts);
  const official=["kubota","kobelco","bull"].includes(slug);
  return <main className="mg-page morgillo-container">
    <StructuredData data={breadcrumbData(content.site.url, [
      { name: "Marcas", path: "/marcas/" },
      { name: brand.name, path: `/marcas/${brand.id}/` },
    ])} />
    <div className={official ? "mg-brand-hero" : "mg-band"}>
      {official && <Image className="mg-brand-photo" src={"/videos/"+slug+"-poster.webp"} alt={brand.name+" trabajando"} fill sizes="100vw" priority/>}
      <div className="mg-brand-copy">
      <p>{slug==="kubota" ? "En el campo" : ["bull","kobelco"].includes(slug) ? "En la construcción" : "Implementos para tu trabajo"}</p>
      {official ? <div className={styles.signature} data-brand={slug}><div className={styles.logoFrame}><Image className={styles.logo} src={"/images/brands/"+slug+".png"} alt={brand.name} width={360} height={112} priority /></div><span className={styles.accent} aria-hidden="true" /></div> : <h1 className="mg-title">{brand.name}</h1>}
      {official && <h1 className="sr-only">{brand.name}</h1>}
      <p>{brand.description}</p>
      <Link className="button button-red" href={"/maquinaria/?marca="+slug}>Consultar catálogo →</Link>
      </div>
    </div>
    <BrandEquipment products={products} phone={getContactNumbers(content.site).ventas}/>
  </main>;
}
export const dynamicParams=false;
export async function generateStaticParams(){return (await getBrands()).map(brand=>({slug:brand.id}));}
