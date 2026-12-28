import { publicBackendUrl } from "./static-runtime";
import { trackConversion } from "./conversions";
type Metric = { kind: "page_view" | "whatsapp_click" | "banner_view" | "banner_click"; area?: string; source?: string; campaign?: string };
let endpoint: Promise<string> | undefined;
function destination() {
  return endpoint ??= fetch("/morgillo-config.json", {cache:"no-store"}).then(r=>r.json()).then(c=>{
    const base=publicBackendUrl(c.backendUrl,["localhost","127.0.0.1"].includes(location.hostname));
    return base ? base+"/api/metrics/" : "";
  }).catch(()=>"");
}
export async function trackMetric(metric: Metric) {
  try {
    if (("globalPrivacyControl" in navigator && navigator.globalPrivacyControl) || navigator.doNotTrack === "1") return;
    let session=sessionStorage.getItem("morgillo-metric-session");
    if(!session){session=crypto.randomUUID();sessionStorage.setItem("morgillo-metric-session",session);}
    const body=JSON.stringify({...metric,session,event_id:crypto.randomUUID(),path:location.pathname});
    const url=await destination(); if(!url)return;
    await fetch(url,{method:"POST",body,headers:{"Content-Type":"text/plain"},credentials:"omit",keepalive:true}).catch(()=>{});
  } catch { /* Measurement must never prevent contact. */ }
}
export function trackWhatsApp(href:string,source="link",campaign="") {
  try {const url=new URL(href); if(!["wa.me","api.whatsapp.com","web.whatsapp.com"].includes(url.hostname))return;
    const number=(url.hostname==="wa.me"?url.pathname:url.searchParams.get("phone")||"").replace(/\D/g,"");
    const area=number.endsWith("942012195")?"repuestos":number.endsWith("942420214")?"servicio":"ventas";
    trackConversion({name:"whatsapp_click",method:"whatsapp",area,source});
    void trackMetric({kind:"whatsapp_click",area,source,campaign});
  }catch{}
}
