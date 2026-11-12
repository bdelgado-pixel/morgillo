import type { Product } from "@/types/content";
export function normalize(value: string) {
  return value.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().trim();
}
export function compatibleCategory(products: Product[], category: string, brand: string): string {
  if (!category || !brand) return category;
  const matches = products.filter(p => normalize(p.brandId) === normalize(brand));
  if (!matches.length || matches.some(p => p.category === category)) return category;
  return matches[0].category;
}
export function productHP(product: Product): number {
  const specs = product.specifications.filter(s => /potencia|horsepower|caballos/.test(normalize(s.label)) || /^(hp|cv|kw)$/.test(normalize(s.unit ?? "")));
  // Motor power first; PTO and required tractor power must never masquerade as engine power.
  const priority = (s: Product["specifications"][number]) => /motor/.test(normalize(s.label)) ? 0 : /nominal/.test(normalize(s.label)) ? 1 : /tdf|toma de fuerza/.test(normalize(s.label)) ? 3 : 2;
  specs.sort((a,b) => priority(a)-priority(b));
  for (const spec of specs) {
    const match = spec.value.match(/\d+(?:[.,]\d+)?/);
    if (!match) continue;
    const value = Number(match[0].replace(",", "."));
    if (!(value > 0)) continue;
    const unit = normalize(`${spec.unit ?? ""} ${spec.value}`);
    if (/\bkw\b/.test(unit)) return value * 1.341022;
    if (/\bcv\b/.test(unit)) return value * 0.98632;
    return value;
  }
  return Infinity;
}
const brandOrder = ["kubota", "kobelco", "bull", "maschio-gaspardo", "inroda"];
export function compareProducts(a: Product, b: Product): number {
  const rank = (id: string) => { const i=brandOrder.indexOf(normalize(id)); return i < 0 ? brandOrder.length : i; };
  const brand = rank(a.brandId)-rank(b.brandId) || a.brandId.localeCompare(b.brandId, "es");
  if (brand) return brand;
  const power = productHP(a)-productHP(b);
  return (Number.isNaN(power) ? 0 : power) || a.model.localeCompare(b.model, "es", {numeric:true}) || a.slug.localeCompare(b.slug);
}

const searchStopWords = new Set(["a", "con", "de", "del", "el", "en", "la", "los", "las", "para", "un", "una", "y"]);

export function matchesProductSearch(product: Product, query: string, brandName = "", categoryName = "") {
  const terms = (normalize(query).match(/[a-z0-9]+/g) ?? []).filter(term => !searchStopWords.has(term));
  const name = normalize(product.name);
  const uses = name.includes("cosechadora") && product.brandId === "kubota" ? "arroz cosecha cosechar" : "";
  const fields = normalize([product.name, product.model, product.brandId, brandName, categoryName, product.description, uses].join(" "));
  const words = fields.match(/[a-z0-9]+/g) ?? [];
  const modelNumbers: string[] = normalize(product.model).match(/\d+/g) ?? [];
  return terms.every(term =>
    words.some(word => word === term || (term.length > 2 && word.startsWith(term))) ||
    (/^\d+$/.test(term) && modelNumbers.includes(term))
  );
}

export function productInquiry(product: Pick<Product, "name" | "model">) {
  const model = product.model.trim();
  const tokens = (value: string) => normalize(value).replace(/[^a-z0-9]+/g, " ").trim();
  const hasModel = (" " + tokens(product.name) + " ").includes(" " + tokens(model) + " ");
  return "Hola, quisiera información sobre " + product.name + (model && !hasModel ? " " + model : "") + ".";
}
