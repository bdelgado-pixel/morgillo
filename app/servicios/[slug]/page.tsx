import Image from "next/image";
import { notFound } from "next/navigation";
import { getContent } from "@/lib/content";
import ContactForm from "@/components/contact/ContactForm";
import { getContactNumbers } from "@/lib/contact";
type Props={params:Promise<{slug:string}>};
export async function generateMetadata({params}:Props){const {slug}=await params;const service=(await getContent()).services.find(item=>item.slug===slug);return {title:(service?.title || "Servicio")+" | Morgillo",description:service?.description,alternates:{canonical:`/servicios/${slug}/`}};}
export default async function ServicePage({params}:Props){
  const {slug}=await params;const data=await getContent();const service=data.services.find(item=>item.slug===slug);
  if(!service)notFound();
  const requirements=slug==="asesoria" ? ["Trabajo que necesitas realizar","Tipo de terreno","Ciudad o región"] : service.requirements;
  return <main className="morgillo-container mg-page">
    <div className="mg-service-layout">
      <div>
        <h1 className="mg-title">{service.title}</h1><p>{service.description}</p>
        <Image src="/images/company/servicio-tecnico-morgillo.webp" alt="Atención técnica en Morgillo" width={700} height={450} style={{width:"100%",height:"auto",marginBlock:22}}/>
        <h2>Para atenderte rápido, ten a la mano</h2><ul>{requirements.map(item=><li key={item}>{item}</li>)}</ul>
      </div>
      <ContactForm numbers={getContactNumbers(data.site)} initialTopic={slug==="repuestos" ? "Repuestos" : slug==="asesoria" ? "Maquinaria" : "Servicio"}/>
    </div>
  </main>;
}
export const dynamicParams=false;
export async function generateStaticParams(){return (await getContent()).services.map(item=>({slug:item.slug}));}
