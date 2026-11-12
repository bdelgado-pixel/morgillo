import Link from "next/link";
import { ArrowUpRight } from "lucide-react";
import { whatsapp } from "@/data/site";
import { getContactNumbers } from "@/lib/contact";
import type { SiteSettings } from "@/types/content";
import styles from "./HomeContact.module.css";

export default function HomeContact({ site }: { site: SiteSettings }) {
  const phone = getContactNumbers(site).ventas;
  return (
    <section className={styles.band} aria-labelledby="home-contact-title">
      <div className="morgillo-container">
        <h2 id="home-contact-title">Hablemos de tu próximo trabajo</h2>
        <div className={styles.actions}>
          {phone && <a href={whatsapp("Hola, quiero conversar sobre mi próximo trabajo.", phone)} target="_blank" rel="noopener noreferrer">Escribir por WhatsApp <ArrowUpRight size={16} aria-hidden="true" /></a>}
          <Link href="/contacto/#sedes">Ver sedes y teléfonos <ArrowUpRight size={16} aria-hidden="true" /></Link>
        </div>
      </div>
    </section>
  );
}
