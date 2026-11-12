import Image from "next/image";
import { ArrowUpRight } from "lucide-react";
import type { SiteSettings } from "@/types/content";
import { formatContactPhone, getContactNumbers } from "@/lib/contact";
import { whatsapp } from "@/data/site";
import styles from "./ServiceHelp.module.css";

export default function ServiceHelp({ site, heading: Heading = "h2" }: { site: SiteSettings; heading?: "h1" | "h2" }) {
  const numbers = getContactNumbers(site);
  const choices = [
    { title: "Necesito un técnico", phone: numbers.servicio, detail: formatContactPhone(numbers.servicio) },
    { title: "Necesito un repuesto", phone: numbers.repuestos, detail: formatContactPhone(numbers.repuestos) },
    { title: "Quiero programar un mantenimiento", phone: numbers.servicio, detail: formatContactPhone(numbers.servicio) },
  ];

  return (
    <section id="ayuda" className={styles.panel} aria-labelledby="service-help-title">
      <div className={styles.copy}>
        <Heading id="service-help-title">¿Se paró tu máquina?</Heading>
        <p>Dinos qué equipo tienes y te conectamos con la persona indicada.</p>
        <ul>
          {choices.filter(choice => choice.phone).map(choice => (
            <li key={choice.title}>
              <a href={whatsapp("Hola, " + choice.title.toLowerCase() + " para mi equipo.", choice.phone)} target="_blank" rel="noopener noreferrer">
                <strong>{choice.title}</strong>
                <span>{choice.detail}<ArrowUpRight size={16} aria-hidden="true" /></span>
              </a>
            </li>
          ))}
        </ul>
      </div>
      <div className={styles.photo}>
        <Image src="/images/company/servicio-tecnico-morgillo.webp" alt="Técnico de Morgillo trabajando en el taller" fill sizes="(max-width: 750px) 100vw, 50vw" />
      </div>
    </section>
  );
}
