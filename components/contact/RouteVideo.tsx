"use client";
import {useState} from "react";
export default function RouteVideo({url}:{url:string}) {
 const [open,setOpen]=useState(false);
 const local=url.includes("1SvZmnwNYb")||url.includes("1580335256623396");
 const parsed=new URL(url);
 const facebook=parsed.hostname.endsWith("facebook.com");
 const id=parsed.hostname==="youtu.be" ? parsed.pathname.slice(1) : parsed.searchParams.get("v");
 const embed=facebook ? "https://www.facebook.com/plugins/video.php?href="+encodeURIComponent(url)+"&show_text=false" : id && /^[a-zA-Z0-9_-]{11}$/.test(id) ? "https://www.youtube-nocookie.com/embed/"+id : null;
 return <div style={{marginBlock:18}}>
  <button type="button" className="button button-red" aria-expanded={open} onClick={()=>setOpen(!open)}>{open ? "Cerrar video" : "▶ Cómo llegar a Morgillo"}</button>
  {open && <div style={{marginTop:12}}>{local ? <video controls playsInline preload="metadata" src="/videos/como-llegar-tarapoto.mp4" poster="/videos/como-llegar-tarapoto.webp" style={{width:"100%",maxHeight:440,background:"#132a5c"}} aria-label="Cómo llegar a Morgillo Tarapoto"/> : embed ? <iframe src={embed} title="Cómo llegar a Morgillo" style={{width:"100%",height:360,border:0}} allow="fullscreen; picture-in-picture" allowFullScreen/> : <p>Consulta el recorrido en la publicación original.</p>}<a href={url} target="_blank" rel="noopener noreferrer" style={{display:"block",textDecoration:"underline"}}>Ver publicación original ↗</a></div>}
 </div>;
}
