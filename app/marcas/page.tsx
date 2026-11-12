import { getBrands, getProducts } from "@/lib/content";
import WorkBrands from "@/components/home/WorkBrands";
export const metadata = { title:"Marcas | Morgillo", alternates:{canonical:"/marcas"} };
export default async function BrandsPage() {
  const [brands,products] = await Promise.all([getBrands(),getProducts()]);
  return <main><WorkBrands brands={brands} products={products} /></main>;
}
