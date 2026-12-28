import ContactForm from "@/components/contact/ContactForm";
import ContactLocations from "@/components/contact/ContactLocations";
import { getSite } from "@/lib/content";
import { getContactNumbers } from "@/lib/contact";
import { withMorgilloTikTok } from "@/data/site";
export const metadata={title:"Sedes y contacto | Morgillo",description:"Encuentra las sedes, teléfonos y horarios de Morgillo. Contacta con ventas, servicio técnico o repuestos para atender tu consulta.",alternates:{canonical:"/contacto/"}};
export default async function ContactPage(){
  const site=await getSite();
  return <main>
    <section className="mg-band" style={{paddingBlock:40}}>
      <div className="morgillo-container" >
        <h1 className="sr-only">Sedes y contacto</h1>
        
        <ContactForm numbers={getContactNumbers(site)} compact/>
      </div>
    </section>
    <ContactLocations phone={site.whatsapp} hours={site.hours}/>
    <section className="morgillo-container mg-page" aria-label="Redes sociales"><h2>Sigue a Morgillo</h2><div className="mg-tabs">{withMorgilloTikTok(site.social).map(social=><a key={social.label} href={social.href} target="_blank" rel="noopener noreferrer">{social.label} ↗</a>)}</div></section>
  </main>;
}
