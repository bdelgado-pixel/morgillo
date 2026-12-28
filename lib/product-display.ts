import type { Product } from "@/types/content";
export function equipmentType(product: Product) {
  const name = product.name.toLowerCase();
  if (name.includes("miniexcavadora")) return "Miniexcavadoras";
  if (name.includes("retroexcavadora")) return "Retroexcavadoras";
  if (name.includes("excavadora")) return "Excavadoras";
  if (name.includes("cosechadora")) return "Cosechadoras";
  if (name.includes("tractor")) return "Tractores";
  if (name.includes("minicargador")) return "Minicargadores";
  if (name.includes("rotavator")) return "Rotavatores";
  if (name.includes("sembradora")) return "Sembradoras";
  if (name.includes("rastra")) return "Rastras";
  return "Otros equipos";
}
export const legacyProductSlugs: Record<string,string> = {
  "demo-tractor":"kubota-m108s", "demo-excavadora":"kobelco-sk210",
  "demo-bull":"bull-hd100-pro", "demo-implemento":"maschio-b230",
};
export function productSlug(slug: string) { return legacyProductSlugs[slug] || slug; }

export function displaySpecification(spec:Product["specifications"][number]) {
  if (spec.unit?.toUpperCase() !== "CV" || !/^\d+(?:[.,]\d+)?$/.test(spec.value)) return spec;
  const hp=Number(spec.value.replace(",","."))*0.98632007;
  return {...spec,value:"≈ "+hp.toLocaleString("es-PE",{maximumFractionDigits:1}),unit:"HP ("+spec.value+" CV)"};
}
export function cardSpecifications(product: Product) {
 const specs=product.specifications;
 const power=specs.find(s=>/potencia neta.*motor/i.test(s.label)) || specs.find(s=>/potencia.*motor/i.test(s.label));
 const other=specs.filter(s=>s!==power && !/potencia|modelo según ficha/i.test(s.label));
 return (power ? [power,...other].slice(0,2) : specs.slice(0,2)).map(displaySpecification);
}
export function productApplication(product:Product) {
 if (!product.description.includes("Consulta las características del equipo")) return product.description;
 const type=equipmentType(product);
 const use:Record<string,string>={
  Tractores:"Para labores agrícolas con implementos compatibles: preparación del terreno y trabajo de campo. Consulta el enganche, la toma de fuerza y la potencia que requiere tu implemento.",
  Cosechadoras:"Para la cosecha de arroz. Revisa el ancho de corte y la capacidad de grano para planificar el trabajo en tu parcela.",
  Excavadoras:"Para excavación y movimiento de tierra. Revisa el alcance, el cucharón y la configuración que necesitas para tu obra.",
  Miniexcavadoras:"Para excavación en áreas con espacio de maniobra reducido. Consulta las dimensiones y los accesorios adecuados para tu proyecto.",
  Retroexcavadoras:"Excavación y carga de material en un mismo equipo. Consulta la configuración del cargador y del brazo para tu trabajo.",
  Minicargadores:"Para cargar y mover material. Revisa la capacidad operativa y los accesorios compatibles con el trabajo que necesitas realizar.",
 };
 return use[type] || product.description;
}
