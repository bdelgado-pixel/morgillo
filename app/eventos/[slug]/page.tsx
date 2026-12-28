import { buildTime } from "@/lib/build-time";
import Link from "next/link";
import Image from "next/image";
import { notFound } from "next/navigation";
import { getEvents } from "@/lib/content";
type Props={params:Promise<{slug:string}>};
export async function generateMetadata({params}:Props){const {slug}=await params;const event=(await getEvents()).find(item=>item.slug===slug&&item.published);return {title:(event?.title || "Evento")+" | Morgillo",description:event?.excerpt,alternates:{canonical:`/eventos/${slug}/`}};}
export default async function EventPage({params}:Props){
  const {slug}=await params;const event=(await getEvents()).find(item=>item.slug===slug&&item.published);
  if(!event)notFound();
  const past=new Date(event.end).getTime()<buildTime;
  const recap=slug==="agriexpo-peru-2026" && past;
  const date=(value:string)=>new Date(value).toLocaleString("es-PE",{timeZone:"America/Lima",day:"numeric",month:"long",year:"numeric",hour:"numeric",minute:"2-digit",hour12:true});
  return <main className="morgillo-container mg-page">
    <Link href="/eventos/">← Eventos</Link>
    <section className="mg-band" style={{marginTop:20}}>
      <p>{past ? "Ya estuvimos" : "Próximo encuentro"}</p>
      <h1 className="mg-title">{recap ? "Así vivimos AgriExpo Perú 2026" : event.title}</h1>
      <p>{date(event.start)} – {date(event.end)}</p><p>{event.place}</p>
      {recap ? <div className="mg-event-recap"><video controls playsInline preload="none" poster="/videos/agriexpo-poster.webp" src="/videos/agriexpo-2026.mp4" aria-label="Resumen de Morgillo en AgriExpo Perú 2026"/><figure><Image src="/videos/agriexpo-8.webp" alt="Atención a visitantes en el stand de Morgillo en AgriExpo" width={540} height={960}/><figcaption>Conversando con quienes trabajan el campo</figcaption></figure><figure><Image src="/videos/agriexpo-16.webp" alt="Tractor Kubota exhibido por Morgillo en AgriExpo" width={540} height={960}/><figcaption>Maquinaria Kubota en nuestro stand</figcaption></figure></div> : event.image && <Image src={event.image} alt={event.title} width={1200} height={700} style={{width:"100%",height:"auto"}}/>}
      {recap && <a href="https://www.instagram.com/reel/DfBVFRBAXMb/" target="_blank" rel="noopener noreferrer">Ver publicación original en Instagram ↗</a>}
    </section>
    <section style={{paddingBlock:25}}>
      <p>{recap ? "Compartimos nuestra participación en AgriExpo Perú 2026, un encuentro con quienes impulsan la agricultura en el Perú." : event.excerpt}</p>
      {!recap && <p style={{whiteSpace:"pre-line"}}>{event.body}</p>}
      <Link className="button button-red" href="/maquinaria/">Consultar equipos del catálogo →</Link>
    </section>
  </main>;
}
export const dynamicParams=false;
export async function generateStaticParams(){return (await getEvents()).filter(item=>item.published).map(item=>({slug:item.slug}));}
