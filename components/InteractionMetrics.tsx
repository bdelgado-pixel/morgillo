"use client";
import { useEffect } from "react";
import { usePathname } from "next/navigation";
import { trackMetric, trackWhatsApp } from "@/lib/analytics";
export default function InteractionMetrics(){
 const path=usePathname();
 useEffect(()=>{void trackMetric({kind:"page_view"});},[path]);
 useEffect(()=>{
  function click(event:MouseEvent){
   const link=(event.target as Element)?.closest?.("a[href]");if(!link)return;
   const campaign=link.getAttribute("data-campaign")||"";
   trackWhatsApp(link.getAttribute("href")||"",campaign?"banner":"link",campaign);
  }
  document.addEventListener("click",click,true);return()=>document.removeEventListener("click",click,true);
 },[]);return null;
}
