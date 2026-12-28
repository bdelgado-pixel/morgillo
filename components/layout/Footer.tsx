"use client";
import Link from "next/link";
import Image from "next/image";
import type { SiteSettings } from "@/types/content";
import { useLocations } from "@/components/locations/LocationsProvider";
import { site as config, withMorgilloTikTok } from "@/data/site";
import { getContactNumbers, formatContactPhone } from "@/lib/contact";
import styles from "./Footer.module.css";
export default function Footer({site}:{site:SiteSettings}){
  const branches=useLocations();
  const numbers=getContactNumbers(site);
  return <footer className={styles.footer}>
    <div className={styles.brand}><div className="morgillo-container"><Link href="/"><Image src={site.logo||"/images/logo-morgillo.webp"} alt="Morgillo, desde 1980" width={210} height={85} style={{height:"auto",width:190}}/></Link></div></div>
    <div className={"morgillo-container "+styles.content}>
      <div><p>Maquinaria agrícola, construcción e implementos, con asesoría, repuestos y servicio técnico.</p><Link className="button button-red" href="/maquinaria/">Ver maquinaria</Link></div>
      <div className={styles.columns}>
        <nav aria-label="Navegación del pie"><h2>Morgillo</h2>{[["Marcas","/marcas/"],["Catálogo","/maquinaria/"],["Servicios","/servicios/"],["Nuestra historia","/empresa/"],["Eventos","/eventos/"],["Novedades","/novedades/"],["Sedes y contacto","/contacto/"]].map(([label,href])=> href==="/novedades/" ? <Link href="/novedades/" key={href} onClick={(e) => { e.preventDefault(); window.location.href = "/novedades/"; }}>{label}</Link> : <Link href={href} key={href}>{label}</Link>)}<a href={config.webmail} target="_blank" rel="noopener noreferrer">Webmail ↗</a></nav>
        <div><h2>Atención</h2>{Object.entries(numbers).map(([area,number])=><a href={"tel:+"+number} key={area}>{area==="ventas" ? "Ventas" : area==="servicio" ? "Servicio" : "Repuestos"} · {formatContactPhone(number)}</a>)}<a href={"tel:+"+(site.office.replace(/\D/g, "").startsWith("51") ? site.office.replace(/\D/g, "") : "51"+site.office.replace(/\D/g, ""))}>Oficina · {formatContactPhone(site.office)}</a><p>{site.hours}</p></div>
        <nav aria-label="Sedes"><h2>Sedes</h2>{branches.map(branch=><Link key={branch.id} href={"/contacto/?sede="+branch.id+"#sedes"}>{branch.nombre}{branch.tipo==="construccion" ? " · En construcción" : branch.tipo==="almacen" ? " · Almacenes" : ""}</Link>)}</nav>
        <div><h2>Síguenos</h2>{withMorgilloTikTok(site.social).map(social=><a key={social.label} href={social.href} target="_blank" rel="noopener noreferrer">{social.label} ↗</a>)}</div>
      </div>
      <p className={styles.legal}>© {new Date().getFullYear()} Morgillo</p>
    </div>
  </footer>;
}
