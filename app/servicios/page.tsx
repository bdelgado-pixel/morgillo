import Link from "next/link";
import ServiceHelp from "@/components/home/ServiceHelp";
import { getSite, getServices } from "@/lib/content";
export const metadata={title:"Servicios | Morgillo",description:"Solicita servicio técnico, mantenimiento, repuestos y asesoría para tu maquinaria. Encuentra el área de atención de Morgillo que necesitas.",alternates:{canonical:"/servicios/"}};
export default async function ServicesPage(){
  const [site,services]=await Promise.all([getSite(),getServices()]);
  return <main>
    <ServiceHelp site={site} heading="h1"/>
    <section className="morgillo-container mg-page">
      <h2 className="mg-title">Elige la ayuda que necesitas</h2>
      <div className="mg-grid">{services.map(service=><Link className="mg-card" href={"/servicios/"+service.slug+"/"} key={service.slug}><h3>{service.title}</h3><p>{service.description}</p><span>Solicitar atención →</span></Link>)}</div>
    </section>
  </main>;
}
