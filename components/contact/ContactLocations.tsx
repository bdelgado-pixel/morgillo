"use client";

import { ArrowUpRight, Clock3, MapPin } from "lucide-react";
import { useLocations } from "@/components/locations/LocationsProvider";
import RouteVideo from "./RouteVideo";
import LocationsMap from "./LocationsMap";
import { branchMapsHref } from "@/data/locations";
import { safeVideoUrl } from "@/lib/locations";
import styles from "@/app/contacto/page.module.css";

export default function ContactLocations({phone,hours}: {phone:string;hours:string}) {
  const branches = useLocations();
  const principal = branches.find(branch=>branch.tipo==='principal');
  if (!branches.length) return null;
  const mapHref = principal && branchMapsHref(principal);
  const video = safeVideoUrl(principal?.videoUrl);
  return <section className={styles.location} aria-labelledby="location-title">
    <div className={styles.locationGridBackground} aria-hidden="true"/>
    <div className="morgillo-container">
      <div className={styles.locationGrid}>
        <div className={styles.locationHeading}>
          <div className={styles.sectionEyebrow}><i/><p>Ubicación</p></div>
          <h2 id="location-title">Visita<span> Morgillo.</span></h2>
          <p className={styles.locationIntro}>Conoce nuestras ubicaciones en el Perú y encuentra la atención que necesitas.</p>
        </div>
        {principal && <div className={styles.address}>
          <div className={styles.addressIcon}><MapPin size={28} strokeWidth={1.6}/></div>
          <span>OFICINA PRINCIPAL · {principal.nombre}</span>
          <h3>{principal.direccion || principal.nombre}</h3>
          {!principal.direccion && principal.descripcion && <p>{principal.descripcion}</p>}
          <div className={styles.addressHours}><Clock3 size={18} strokeWidth={1.8}/><p>{principal.horario || hours}</p></div>
          {video && <RouteVideo url={video}/>}
          {mapHref && <a href={mapHref} target="_blank" rel="noopener noreferrer" className={styles.mapButton}><span>Abrir en Google Maps</span><ArrowUpRight size={19} strokeWidth={1.8}/></a>}
        </div>}
      </div>
      <LocationsMap phone={phone} hours={hours}/>
    </div>
  </section>;
}
