import Image from "next/image";
import Link from "next/link";
import { getLocations } from "@/lib/content";
import styles from "./CompanySection.module.css";
export default async function CompanySection(){
  const branches=await getLocations();
  const active=branches.filter(branch=>["principal","sucursal"].includes(branch.tipo)).length;
  return <section className={"morgillo-container "+styles.section} aria-labelledby="home-company-title">
    <div className={styles.photo}><Image src="/images/company/arrozales-morgillo.webp" alt="Tractor Kubota trabajando en el arrozal" fill sizes="(max-width:700px) 100vw, 50vw"/></div>
    <div><p>Somos Morgillo</p><h2 id="home-company-title">En el campo<br/>desde 1980</h2><p>Maquinaria y respaldo para quienes trabajan la tierra y construyen el futuro.</p>
      <div className={styles.facts}><div><strong>1980</strong><span>Nuestro inicio</span></div><div><strong>{active}</strong><span>Sedes con atención</span></div></div>
      <Link href="/empresa/">Conoce nuestra historia →</Link>
    </div>
  </section>;
}
