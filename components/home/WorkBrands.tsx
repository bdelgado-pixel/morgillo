import Image from "next/image";
import Link from "next/link";
import type { Brand, Product } from "@/types/content";
import styles from "./WorkBrands.module.css";

const sectors = [
  { label: "Campo", ids: ["kubota"] },
  { label: "Construcción", ids: ["kobelco", "bull"] },
];

const lines: Record<string, string> = {
  kubota: "Tractores y cosechadoras",
  kobelco: "Excavadoras y miniexcavadoras",
  bull: "Retroexcavadoras y minicargadores",
};

export default function WorkBrands({ brands, products }: { brands: Brand[]; products: Product[] }) {
  const groups = sectors.map(sector => ({
    ...sector,
    brands: sector.ids.flatMap(id => brands.filter(brand => brand.id === id)),
  })).filter(sector => sector.brands.length);
  const implementsCount = products.filter(product => product.category === "implementos").length;
  if (!groups.length) return null;

  return (
    <section className={"morgillo-container " + styles.section} aria-label="Marcas por terreno">
      <div className={styles.sectors}>
        {groups.map(sector => (
          <div key={sector.label} className={styles.sector} data-sector={sector.label}>
            <h2>{sector.label}</h2>
            <div className={styles.cards}>
              {sector.brands.map(brand => {
                const count = products.filter(product => product.brandId === brand.id).length;
                return (
                  <Link key={brand.id} href={"/marcas/" + brand.id + "/"} className={styles.card} data-brand={brand.id}>
                    {<div className={styles.photo}><Image src={"/videos/" + brand.id + "-poster.webp"} alt="" fill sizes="(max-width: 700px) 100vw, 33vw" /></div>}
                    <div className={styles.copy}>
                      <h3><Image className={styles.brandLogo} src={"/images/brands/" + brand.id + ".png"} alt={brand.name} width={360} height={120} /></h3>
                      <p>{lines[brand.id]}</p>
                      <strong>{count ? "Ver " + count + (count === 1 ? " equipo" : " equipos") : "Conocer la marca"} →</strong>
                    </div>
                  </Link>
                );
              })}
            </div>
            {sector.label === "Campo" && <div className={styles.implementBrands}>{brands.filter(brand => !["kubota","kobelco","bull"].includes(brand.id)).map(brand=><Link key={brand.id} href={"/marcas/"+brand.id+"/"}><strong>{brand.name}</strong><span>{brand.description}</span><b>Ver implementos →</b></Link>)}</div>}
            {sector.label === "Campo" && implementsCount > 0 && (
              <Link className={styles.implements} href="/maquinaria/?categoria=implementos">
                <strong>Implementos</strong> para preparar y sembrar. Ver {implementsCount} equipos →
              </Link>
            )}
          </div>
        ))}
      </div>
    </section>
  );
}
