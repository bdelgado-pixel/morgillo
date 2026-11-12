import WorkBrands from "@/components/home/WorkBrands";
import type { Metadata } from "next";
import Image from "next/image";
import Link from "next/link";
import { ArrowUpRight, Compass, Handshake, Package, Target, Wrench } from "lucide-react";
import { getBrands, getProducts, getSite } from "@/lib/content";
import { company } from "@/data/company";
import { whatsapp } from "@/data/site";
import HomeContact from "@/components/home/HomeContact";
import styles from "./page.module.css";

export const metadata: Metadata = {
  title: "Empresa | Morgillo",
  description: "Conoce el origen de Morgillo en Tarapoto, nuestra misión y visión, y nuestro compromiso con la agricultura y la construcción.",
  alternates: { canonical: "/empresa" },
};

const commitments = [
  { icon: Handshake, title: "Servicio técnico", text: "Atención y mantenimiento para tu maquinaria.", href: "/servicios/servicio-tecnico" },
  { icon: Wrench, title: "Repuestos", text: "Consulta la compatibilidad y disponibilidad para tu equipo.", href: "/contacto/" },
  { icon: Package, title: "Sedes con atención", text: "Consulta la dirección y atención de la sede más cercana.", href: "/contacto/#sedes" },
];

export default async function CompanyPage() {
  const [site, brands, products] = await Promise.all([getSite(), getBrands(), getProducts()]);
  const contact = whatsapp("Hola, quisiera conocer las soluciones de maquinaria y respaldo de Morgillo.", site.whatsapp);
  return <main className={styles.page}>
    <section id="historia" className={styles.history} aria-labelledby="company-page-title">
      <div className="morgillo-container">
        <nav aria-label="Ruta de navegación" className={styles.breadcrumb}>
          <Link href="/">Inicio</Link><span aria-hidden="true">/</span><span>Nuestra historia</span>
        </nav>
        <h1 id="company-page-title">Del arroz de la selva a todo el Perú</h1>
        <p className={styles.historyIntro}>La historia de Morgillo, en una línea de tiempo.</p>
        <ol className={styles.timeline}>
          <li>
            <h2 className={styles.milestone}>1980</h2>
            <div className={styles.timelinePhoto}>
              <Image src="/images/company/arrozales-morgillo.webp" alt="Tractor trabajando en un arrozal" fill priority sizes="(max-width: 700px) 100vw, 33vw" />
            </div>
            <p>{company.about[0]}</p>
          </li>
          <li>
            <h2 className={styles.milestone}>Expansión</h2>
            <div className={styles.timelinePhoto}>
              <Image src="/images/company/entrega-excavadora-morgillo.webp" alt="Entrega de una excavadora Kobelco" fill sizes="(max-width: 700px) 100vw, 33vw" />
            </div>
            <p>Morgillo incorpora maquinaria de construcción con Kobelco y BULL.</p>
          </li>
          <li>
            <h2 className={styles.milestone}>Hoy</h2>
            <div className={styles.timelinePhoto}>
              <Image src="/images/company/servicio-tecnico-morgillo.webp" alt="Técnico de Morgillo trabajando en el taller" fill sizes="(max-width: 700px) 100vw, 33vw" />
            </div>
            <p>Campo y construcción, con repuestos, servicio técnico y sedes en el Perú.</p>
          </li>
        </ol>
      </div>
    </section>

    <section className={styles.section} aria-labelledby="welcome-title">
      <div className="morgillo-container">
        <div className={styles.welcome}>
          <div>
            <h2 id="welcome-title">Bienvenido a <em>Morgillo.</em></h2>
            <p>{company.about[1]}</p>
            <p>{company.about[2]}</p>
            <a href={contact} target="_blank" rel="noopener noreferrer" className={styles.textLink}>Conversemos sobre tu proyecto<ArrowUpRight size={19} aria-hidden="true" /></a>
          </div>
          <div className={styles.welcomePhoto}>
            <Image src="/images/company/maquinaria-morgillo.webp" alt="Maquinaria Kubota en las instalaciones de Morgillo" fill sizes="(max-width: 700px) 100vw, 45vw" />
          </div>
        </div>
      </div>
    </section>

    <section id="proposito" className={`${styles.section} ${styles.purpose}`} aria-labelledby="purpose-title"><div className="morgillo-container">
      <div className={styles.sectionHeader}><div><p className={styles.eyebrow}>Nuestro propósito</p><h2 id="purpose-title">Lo que hacemos.<br /><em>Hacia dónde vamos.</em></h2></div><p>Una misma dirección: ayudarte a avanzar con equipos y atención en los que puedas confiar.</p></div>
      <div className={styles.purposeGrid}><article><span className={styles.purposeIcon}><Target size={27} /></span><p>Nuestra misión</p><h3>Equiparte para avanzar.</h3><p>{company.mission}</p></article><article><span className={styles.purposeIcon}><Compass size={27} /></span><p>Nuestra visión</p><h3>Ser tu primera opción.</h3><p>{company.vision}</p></article></div>
    </div></section>

    <section className={styles.section} aria-labelledby="commitment-title"><div className="morgillo-container">
      <div className={styles.sectionHeader}><div><p className={styles.eyebrow}>Nuestro compromiso</p><h2 id="commitment-title">La máquina importa.<br /><em className={styles.accentBand}>El respaldo también.</em></h2></div><p>Desde la primera consulta hasta el cuidado de tu equipo: contamos con asesoría, repuestos y servicio técnico.</p></div>
      <div className={styles.commitments}>{commitments.map(({ icon: Icon, title, text, href }) => <article key={title}><Icon size={28} strokeWidth={1.6} /><h3><Link href={href}>{title}</Link></h3><p>{text}</p></article>)}</div>
    </div></section>

    <WorkBrands brands={brands} products={products} />

    <HomeContact site={site}/>
  </main>;
}
