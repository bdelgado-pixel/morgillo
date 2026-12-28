"use client";
import Image from "next/image";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { Menu, X, ChevronDown } from "lucide-react";
import { FaWhatsapp, FaYoutube, FaInstagram, FaLinkedinIn, FaTiktok, FaFacebookF } from "react-icons/fa";
import { whatsapp, withMorgilloTikTok } from "@/data/site";
import { getContactNumbers, formatContactPhone } from "@/lib/contact";
import type { Brand, CategoryItem, SiteSettings } from "@/types/content";
import styles from "./Header.module.css";

export default function Header({ site, brands, categories }: {
  site: SiteSettings; brands: Brand[]; categories: CategoryItem[]; hasNews?: boolean;
}) {
  const [open, setOpen] = useState(false);
  const [dropdown, setDropdown] = useState("");
  const path = usePathname();
  const root = useRef<HTMLElement>(null);
  const salesPhone = getContactNumbers(site).ventas;
  const networks = withMorgilloTikTok(site.social);
  const socialIcons = [
    { label: "YouTube", Icon: FaYoutube },
    { label: "Instagram", Icon: FaInstagram },
    { label: "LinkedIn", Icon: FaLinkedinIn },
    { label: "TikTok", Icon: FaTiktok },
    { label: "Facebook", Icon: FaFacebookF },
  ];
  useEffect(() => {
    function close(event: MouseEvent) {
      if (!root.current?.contains(event.target as Node)) { setDropdown(""); setOpen(false); }
    }
    document.addEventListener("pointerdown", close);
    return () => document.removeEventListener("pointerdown", close);
  }, []);
  function finish() { setOpen(false); setDropdown(""); }
  const items = [
    ["/servicios", "Servicios"], ["/empresa", "Nuestra historia"],
    ["/novedades", "Novedades"], ["/contacto", "Sedes y contacto"],
  ];
  return <header ref={root} className={styles.header} onKeyDown={event => {
    if (event.key === "Escape") {
      const id = dropdown ? "nav-" + dropdown : "nav-toggle";
      finish();
      document.getElementById(id)?.focus();
    }
  }}>
    <div className={styles.help}>
      <div className={"morgillo-container " + styles.topRow}>
        <div className={styles.helpPrompt}><span>¿Se paró tu máquina? Técnico y repuestos en un toque</span><Link className={styles.helpLink} onClick={finish} href="/servicios/#ayuda">Pedir ayuda</Link></div>
        <div className={styles.desktopContact}>
          <nav className={styles.socials} aria-label="Redes sociales">
            {socialIcons.map(({ label, Icon }) => {
              const network = networks.find(item => item.label.toLowerCase() === label.toLowerCase());
              return network ? <a key={label} href={network.href} aria-label={label} title={label} target="_blank" rel="noopener noreferrer"><Icon size={13} aria-hidden="true" /></a> : null;
            })}
          </nav>
          <a className={styles.sales} href={"tel:+" + salesPhone}><span>Ventas</span><strong>{formatContactPhone(salesPhone)}</strong></a>
        </div>
      </div>
    </div>
    <div className={"morgillo-container " + styles.row}>
      <Link href="/" onClick={finish} aria-label="Morgillo, inicio"><Image src={site.logo || "/images/logo-morgillo.webp"} width={190} height={78} alt="Morgillo, desde 1980" className={styles.logo} priority /></Link>
      <button className={styles.toggle} id="nav-toggle" type="button" aria-expanded={open} aria-controls="main-navigation" aria-label={open ? "Cerrar menú" : "Abrir menú"} onClick={() => setOpen(!open)}>{open ? <X /> : <Menu />}</button>
      <nav id="main-navigation" className={styles.nav} data-open={open} aria-label="Navegación principal">
        <Link href="/" onClick={finish} aria-current={path === "/" ? "page" : undefined}>Inicio</Link>
        {[{ id:"brands", label:"Marcas", href:"/marcas", links:brands.map(brand => ({href:"/marcas/" + brand.id, label:brand.name})) },
          { id:"catalog", label:"Catálogo", href:"/maquinaria", links:categories.map(category => ({href:"/maquinaria?categoria=" + category.id, label:category.name})) }].map(group => (
          <div key={group.id} className={styles.group}>
            <button type="button" id={"nav-" + group.id} aria-expanded={dropdown === group.id} aria-controls={"menu-" + group.id} onClick={() => setDropdown(dropdown === group.id ? "" : group.id)}>{group.label}<ChevronDown size={14} /></button>
            <div id={"menu-" + group.id} className={styles.dropdown} hidden={dropdown !== group.id}>
              {group.links.map(link => <Link key={link.href} href={link.href} onClick={finish}>{link.label}</Link>)}
              <Link href={group.href} onClick={finish}>Ver {group.label.toLowerCase()} →</Link>
            </div>
          </div>
        ))}
        {items.map(([href,label]) => href === "/novedades" ? <Link key={href} href="/novedades/" onClick={(e) => { e.preventDefault(); finish(); window.location.href = "/novedades/"; }} aria-current={path.startsWith(href) ? "page" : undefined}>{label}</Link> : <Link key={href} href={href} onClick={finish} aria-current={path.startsWith(href) ? "page" : undefined}>{label}</Link>)}
        <a href="https://webmail.supremecluster.com/" target="_blank" rel="noopener noreferrer" onClick={finish}>Web mail</a>
      </nav>
      <div className={styles.actions}><a aria-label="Consultar por WhatsApp" href={whatsapp(undefined, site.whatsapp)} target="_blank" rel="noopener noreferrer"><FaWhatsapp size={27} /></a></div>
    </div>
  </header>;
}
