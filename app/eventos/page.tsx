import { buildTime } from "@/lib/build-time";
import Link from "next/link";
import Image from "next/image";
import { getEvents } from "@/lib/content";
export const metadata={title:"Eventos | Morgillo",description:"Conoce los próximos eventos y las participaciones de Morgillo en encuentros de maquinaria y agricultura en el Perú.",alternates:{canonical:"/eventos/"}};
export default async function EventsPage(){
  const events=(await getEvents()).filter(event=>event.published);
  const now=buildTime;
  const groups=[{title:"Próximos eventos",items:events.filter(event=>new Date(event.end).getTime()>=now)},{title:"Ya estuvimos",items:events.filter(event=>new Date(event.end).getTime()<now)}];
  return <main className="morgillo-container mg-page"><h1 className="mg-title">Morgillo cerca de ti</h1>
    {groups.map(group=><section key={group.title} style={{marginBlock:32}}><h2 className="mg-title">{group.title}</h2>
      {group.items.length ? <div className="mg-grid">{group.items.map(event=><Link className="mg-card" key={event.slug} href={"/eventos/"+event.slug+"/"}>
        {event.image && <Image src={event.image} width={2000} height={952} alt={"Afiche de " + event.title} sizes="(max-width: 1280px) 100vw, 1232px" style={{width:"100%",height:"auto",objectFit:"contain"}}/>}
        <h3>{event.title}</h3><p>{event.place}</p><span>{new Date(event.start).toLocaleDateString("es-PE",{timeZone:"America/Lima",day:"numeric",month:"long",year:"numeric"})}</span>
      </Link>)}</div>:<p>Consulta nuestras novedades para conocer las próximas actividades.</p>}
    </section>)}
  </main>;
}
