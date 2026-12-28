import { getBrands, getProducts } from "@/lib/content";
import WorkBrands from "@/components/home/WorkBrands";
export const metadata = { title:"Marcas | Morgillo", description:"Explora las marcas de maquinaria agrícola, construcción e implementos y consulta sus equipos disponibles en Morgillo.", alternates:{canonical:"/marcas/"} };
export default async function BrandsPage() {
  const [brands,products] = await Promise.all([getBrands(),getProducts()]);
  return <main><h1 className="sr-only">Marcas de maquinaria</h1><WorkBrands brands={brands} products={products} /></main>;
}
