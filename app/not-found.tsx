import Link from "next/link";
const marcas = [
  { label: "Campo: Kubota", href: "/marcas/kubota/", bg: "#e8701a", fg: "#12294f" },
  { label: "Construcción: Kobelco", href: "/marcas/kobelco/", bg: "#17a3a8", fg: "#ffffff" },
  { label: "Construcción: BULL", href: "/marcas/bull/", bg: "#f2a81c", fg: "#12294f" },
];
export default function NotFound(){return <main className="mg-band" style={{textAlign:"center",padding:"70px 24px"}}>
 <p>404 · Página no encontrada</p><h1 className="mg-title">ESTE CAMINO NO EXISTE</h1><p>Pero te llevamos a donde está tu trabajo.</p>
 <div className="mg-tabs" style={{justifyContent:"center"}}>{marcas.map(m=><Link key={m.href} className="button" href={m.href} style={{background:m.bg,color:m.fg,fontWeight:700}}>{m.label}</Link>)}</div><Link href="/" style={{textDecoration:"underline"}}>Volver al inicio</Link>
 </main>;}
