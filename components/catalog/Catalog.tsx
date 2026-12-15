"use client";
import {
  FormEvent,
  useMemo,
  useSyncExternalStore,
  useEffect,
  useState,
} from "react";
import {
  usePathname,
  useRouter,
  useSearchParams,
} from "next/navigation";
import {
  SlidersHorizontal,
  X,
} from "lucide-react";
import type {
  Brand,
  CategoryItem,
  Product,
} from "@/types/content";
import { equipmentType } from "@/lib/product-display";
import ProductCard from "./ProductCard";
import styles from "./Catalog.module.css";
import { whatsapp } from "@/data/site";
import { normalize, compatibleCategory, compareProducts, matchesProductSearch } from "@/lib/catalog";
import { useLiveCatalog } from "@/lib/live-catalog";
type CatalogProps = {products: Product[]; brands: Brand[]; categories: CategoryItem[]; salesPhone: string};
const subscribe = () => () => {};
const clientSnapshot = () => true;
const serverSnapshot = () => false;

export default function Catalog(props: CatalogProps) {
  // Exported HTML cannot know the visitor's query string: hydrate a stable state first.
  const ready = useSyncExternalStore(subscribe, clientSnapshot, serverSnapshot);
  if (!ready) return <section className={styles.section} aria-busy="true"><div className="morgillo-container"><p role="status">Preparando catálogo…</p></div></section>;
  return <CatalogContent {...props} />;
}
function CatalogContent(props: CatalogProps) {
  const { salesPhone } = props;
  // Catálogo en vivo: parte del estático (SEO + primer pintado) y se actualiza desde el CMS.
  const { products, brands, categories } = useLiveCatalog({
    products: props.products,
    brands: props.brands,
    categories: props.categories,
  });
  const [filtersOpen, setFiltersOpen] = useState(false);
  const router =
    useRouter();
  const pathname =
    usePathname();
  const searchParams =
    useSearchParams();
  const requestedCategory =
    searchParams.get(
      "categoria",
    ) ?? "";
  const brand =
    searchParams.get(
      "marca",
    ) ?? "";
  const query =
    searchParams.get(
      "q",
    ) ?? "";
  const type = searchParams.get("tipo") ?? "";
  const category = compatibleCategory(products, requestedCategory, brand);
  function matchesContext(product:Product) { return (!category || product.category === category) && (!brand || product.brandId === brand); }
  const types = [...new Set(products.filter(matchesContext).map(equipmentType))];
  useEffect(() => {
    if (category === requestedCategory) return;
    const next = new URLSearchParams(searchParams.toString());
    if (category) next.set("categoria", category); else next.delete("categoria");
    router.replace(`${pathname}?${next}`, {scroll:false});
  }, [category, requestedCategory, searchParams, router, pathname]);
  const [
    searchDraft,
    setSearchDraft,
  ] = useState(() => ({
    source: query,
    value: query,
  }));
  const search =
    searchDraft.source === query
      ? searchDraft.value
      : query;
  function setSearch(
    value: string,
  ) {
    setSearchDraft({
      source: query,
      value,
    });
  }
  /* =========================================================
     HELPERS
  ========================================================= */
  function replaceParams(
    changes: Record<
      string,
      string
    >,
  ) {
    const next =
      new URLSearchParams(
        searchParams.toString(),
      );
    Object.entries(
      changes,
    ).forEach(
      ([
        key,
        value,
      ]) => {
        const clean =
          value.trim();
        if (clean) {
          next.set(
            key,
            clean,
          );
        } else {
          next.delete(
            key,
          );
        }
      },
    );
    const nextCategory = next.get("categoria") ?? "";
    const nextBrand = next.get("marca") ?? "";
    if ("categoria" in changes && nextCategory && nextBrand && compatibleCategory(products, nextCategory, nextBrand) !== nextCategory) {
      next.delete("marca");
    } else if ("marca" in changes) {
      const compatible = compatibleCategory(products, nextCategory, nextBrand);
      if (compatible) next.set("categoria", compatible);
    }
    if ("categoria" in changes || "marca" in changes) next.delete("tipo");
    const value = next.toString();
    router.replace(
      value
        ? `${pathname}?${value}`
        : pathname,
      {
        scroll: false,
      },
    );
  }
  function submitSearch(
    event: FormEvent<HTMLFormElement>,
  ) {
    event.preventDefault();
    replaceParams({
      q: search,
    });
  }
  function clearFilters() {
    setSearch("");
    router.replace(
      pathname,
      {
        scroll: false,
      },
    );
  }
  /* =========================================================
     FILTER
  ========================================================= */
  const results =
    useMemo(() => {
      return products.filter(
        (product) => {
          const matchesCategory =
            !category ||
            product.category ===
              category;
          const matchesBrand =
            !brand ||
            normalize(
              product.brandId,
            ) ===
              normalize(
                brand,
              );
          const brandName =
            brands.find(
              (item) =>
                normalize(
                  item.id,
                ) ===
                normalize(
                  product.brandId,
                ),
            )?.name ?? "";
          const categoryName = categories.find(item => item.id === product.category)?.name;
          const matchesQuery = matchesProductSearch(product, query, brandName, categoryName);
          return (
            matchesCategory &&
            matchesBrand &&
            matchesQuery && (!type || equipmentType(product) === type)
          );
        },
         ).sort(compareProducts);
    }, [
      products,
      brands,
      categories,
      category,
      brand,
      query,
      type,
    ]);
  const hasFilters =
    Boolean(
      category ||
        brand ||
        query || type,
    );
  const activeCategory =
    categories.find(
      (item) =>
        item.id ===
        category,
    );
  const activeBrand =
    brands.find(
      (item) =>
        normalize(
          item.id,
        ) ===
        normalize(
          brand,
        ),
    );
  return (
    <section className={styles.section} aria-label="Catálogo de maquinaria">
      <div className="morgillo-container">
        <form className={styles.searchBar} onSubmit={submitSearch}>
          <label htmlFor="catalog-search">Buscar equipo</label>
          <input id="catalog-search" name="q" type="search" value={search} onChange={event=>setSearch(event.target.value)} placeholder="Ej. tractor Kubota 108, arroz…" />
          <button type="submit">Buscar</button>
        </form>
        <button className={styles.filterToggle} type="button" aria-expanded={filtersOpen} aria-controls="catalog-filters" onClick={()=>setFiltersOpen(!filtersOpen)}><SlidersHorizontal size={18}/> {filtersOpen ? "Ocultar filtros" : "Ver filtros"}</button>
        <div className={styles.layout}>
          <aside id="catalog-filters" className={styles.filterPanel} data-open={filtersOpen} aria-label="Filtros">
            <h2>Terreno</h2>
            <button type="button" aria-pressed={!category} onClick={()=>replaceParams({categoria:""})}>Todos ({products.length})</button>
            {categories.map(item=><button type="button" key={item.id} aria-pressed={category===item.id} onClick={()=>replaceParams({categoria:item.id})}>{item.name} ({products.filter(product=>product.category===item.id).length})</button>)}
            <h2>Marca</h2>
            <button type="button" aria-pressed={!brand} onClick={()=>replaceParams({marca:""})}>Todas</button>
            {brands.map(item=><button type="button" key={item.id} aria-pressed={brand===item.id} onClick={()=>replaceParams({marca:item.id})}>{item.name} ({products.filter(product=>product.brandId===item.id).length})</button>)}
            <h2>Tipo de equipo</h2>
            <button type="button" aria-pressed={!type} onClick={()=>replaceParams({tipo:""})}>Todos</button>
            {types.map(item=><button type="button" key={item} aria-pressed={type===item} onClick={()=>replaceParams({tipo:item})}>{item} ({products.filter(product=>matchesContext(product)&&equipmentType(product)===item).length})</button>)}
            {hasFilters && <button type="button" onClick={clearFilters}>Limpiar filtros <X size={14}/></button>}
          </aside>
          <div>
            <p role="status" aria-live="polite">{results.length} {results.length===1 ? "equipo encontrado" : "equipos encontrados"}{activeCategory ? " · "+activeCategory.name : ""}{activeBrand ? " · "+activeBrand.name : ""}{query ? " · "+query : ""}</p>
            <p className={styles.specNote}>Potencia en HP. Se conserva la distinción entre neta y bruta de cada ficha técnica.</p>
            {results.length ? <div className={styles.grid}>{results.map(product=><ProductCard key={product.id} product={product} salesPhone={salesPhone}/>)}</div> : <div className={styles.empty}>
              <h2>Te ayudamos a encontrar el equipo</h2>
              <p>Prueba con otro trabajo, modelo o marca.</p>
              <button type="button" onClick={clearFilters}>Ver todos los equipos</button>
              <a href={whatsapp("Hola, busco maquinaria para: "+query,salesPhone)} target="_blank" rel="noopener noreferrer">Consultar por WhatsApp →</a>
            </div>}
          </div>
        </div>
      </div>
    </section>
  );
}
