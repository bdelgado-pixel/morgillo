"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import type { Product } from "@/types/content";
import { findLiveProduct } from "@/lib/live-catalog";
import { productSlug, productApplication, displaySpecification } from "@/lib/product-display";
import { getContactNumbers } from "@/lib/contact";
import { productInquiry } from "@/lib/catalog";
import { whatsapp } from "@/data/site";
import QuoteButton from "@/components/catalog/QuoteButton";

const marcas = [
  { label: "Campo: Kubota", href: "/marcas/kubota/", bg: "#e8701a", fg: "#12294f" },
  { label: "Construcción: Kobelco", href: "/marcas/kobelco/", bg: "#17a3a8", fg: "#ffffff" },
  { label: "Construcción: BULL", href: "/marcas/bull/", bg: "#f2a81c", fg: "#12294f" },
];

function Original() {
  return <main className="mg-band" style={{ textAlign: "center", padding: "70px 24px" }}>
    <p>404 · Página no encontrada</p><h1 className="mg-title">ESTE CAMINO NO EXISTE</h1><p>Pero te llevamos a donde está tu trabajo.</p>
    <div className="mg-tabs" style={{ justifyContent: "center" }}>{marcas.map(m => <Link key={m.href} className="button" href={m.href} style={{ background: m.bg, color: m.fg, fontWeight: 700 }}>{m.label}</Link>)}</div>
    <Link href="/" style={{ textDecoration: "underline" }}>Volver al inicio</Link>
  </main>;
}

export default function NotFound() {
  const [estado, setEstado] = useState<"buscando" | "nada" | "ok">("buscando");
  const [prod, setProd] = useState<Product | null>(null);
  const [phone, setPhone] = useState("");

  useEffect(() => {
    const m = /^\/maquinaria\/([^/]+)\/?$/.exec(window.location.pathname);
    // eslint-disable-next-line react-hooks/set-state-in-effect
    if (!m) { setEstado("nada"); return; }
    let alive = true;
    void findLiveProduct(productSlug(decodeURIComponent(m[1]))).then((r) => {
      if (!alive) return;
      if (r) { setProd(r.product); setPhone(getContactNumbers(r.site).ventas); setEstado("ok"); }
      else setEstado("nada");
    });
    return () => { alive = false; };
  }, []);

  if (estado === "buscando") {
    return <main className="mg-band" style={{ textAlign: "center", padding: "70px 24px" }}><p role="status">Cargando equipo…</p></main>;
  }

  if (estado === "ok" && prod) {
    const img = prod.images[0];
    const cat = prod.category === "agricola" ? "Campo" : prod.category === "construccion" ? "Construcción" : "Implementos";
    return <main className="mg-page morgillo-container">
      <nav className="mg-tabs" aria-label="Ruta de navegación"><Link href="/maquinaria/">Catálogo</Link></nav>
      <section style={{ display: "grid", gap: 28, gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", alignItems: "start" }} aria-labelledby="equipment-title">
        <div>
          {img
            // eslint-disable-next-line @next/next/no-img-element
            ? <img src={img.url} alt={img.alt || prod.name} style={{ width: "100%", borderRadius: 16, background: "var(--surface)" }} />
            : <div style={{ aspectRatio: "4/3", borderRadius: 16, background: "var(--surface)" }} />}
        </div>
        <div>
          <p>{cat}</p>
          <h1 id="equipment-title" className="mg-title">{prod.name}</h1>
          <p>{productApplication(prod)}</p>
          <dl style={{ display: "grid", gap: 8, margin: "16px 0" }}>
            {prod.specifications.map(displaySpecification).slice(0, 10).map((spec, i) => (
              <div key={i} style={{ display: "flex", justifyContent: "space-between", gap: 12, borderBottom: "1px solid var(--line, #eee)", paddingBottom: 6 }}>
                <dt style={{ color: "var(--muted, #667)" }}>{spec.label}</dt><dd style={{ fontWeight: 600, textAlign: "right" }}>{spec.value} {spec.unit}</dd>
              </div>
            ))}
          </dl>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 10 }}>
            <QuoteButton maquina={prod.name} modelo={prod.model || ""} variant="page" />
            {phone && <a className="button button-red" href={whatsapp(productInquiry(prod), phone)} target="_blank" rel="noopener noreferrer">Consultar por WhatsApp →</a>}
          </div>
        </div>
      </section>
    </main>;
  }

  return <Original />;
}
