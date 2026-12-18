import { cache } from "react";
import { readFile } from "node:fs/promises";
import path from "node:path";
import { parseLocations } from "@/lib/locations";
import type { ContentSnapshot } from "@/types/content";
import * as mock from "@/data/mock/content";
import { site, categories } from "@/data/site";

// Fotos mal cargadas en el CMS que NO deben mostrarse en la web (se ocultan hasta corregirlas en el panel).
const HIDDEN_IMAGE_IDS = new Set<string>([
  "150f6119-dc9e-4d34-8406-a83c38653857", // Foto de M108S subida por error en "M8540N cabinado"
]);
function stripHiddenImages(data: ContentSnapshot): ContentSnapshot {
  if (!Array.isArray(data.products) || HIDDEN_IMAGE_IDS.size === 0) return data;
  return {
    ...data,
    products: data.products.map((product) =>
      Array.isArray(product.images)
        ? { ...product, images: product.images.filter((img) => !HIDDEN_IMAGE_IDS.has(img.id)) }
        : product,
    ),
  };
}

export function cmsOrigin() {
  const url = new URL(process.env.CMS_INTERNAL_URL || "http://127.0.0.1:8000");
  if (!["http:", "https:"].includes(url.protocol) || url.username || url.password) throw new Error("CMS_INTERNAL_URL inválida");
  return url.origin;
}
export const getContent = cache(async (): Promise<ContentSnapshot> => {
  if (process.env.MORGILLO_STATIC_EXPORT === "1") {
    const data = JSON.parse(await readFile(path.join(process.cwd(), ".static/content.json"), "utf8")) as ContentSnapshot;
    if (parseLocations(data.locations) === null) throw new Error("Actualiza el backend y prepara la copia pública con las sedes del CMS.");
    return stripHiddenImages(data);
  }
  if (process.env.CONTENT_SOURCE === "mock") return {
    ...mock, categories: [...categories], services: [], locations: [], serverNow: new Date().toISOString(),
    site: {...site,logo:"/images/logo-morgillo.webp",heroImage:"/images/hero-morgillo.webp",
      heroTitle:"Maquinaria para hacer avanzar tus proyectos.",heroDescription:"Maquinaria agrícola, construcción e implementos.",
      companyTitle:"Maquinaria que mueve proyectos.",companyDescription:"Maquinaria agrícola, construcción e implementos, con asesoría, repuestos y servicio técnico.",
      seoDescription:"Maquinaria agrícola y de construcción."},
  };
  const response = await fetch(`${cmsOrigin()}/api/content/`,{cache:"no-store",signal:AbortSignal.timeout(8000)});
  if (!response.ok) throw new Error(`CMS no disponible (${response.status})`);
  const data = await response.json() as ContentSnapshot;
  if (!data.site || !Array.isArray(data.products) || !Array.isArray(data.brands) || parseLocations(data.locations) === null) throw new Error("Respuesta del CMS inválida; revisa la actualización de las sedes.");
  return stripHiddenImages(data);
});
export async function getProducts() {return (await getContent()).products;}
export async function getProduct(slug:string) {return (await getProducts()).find(product=>product.slug===slug);}
export async function getBrands() {return (await getContent()).brands;}
export async function getCategories() {return (await getContent()).categories;}
export async function getCampaigns() {return (await getContent()).campaigns;}
export async function getArticles() {return (await getContent()).articles;}
export async function getEvents() {return (await getContent()).events;}
export async function getSite() {return (await getContent()).site;}
export async function getServices() {return (await getContent()).services;}
export async function getLocations() {return (await getContent()).locations;}
