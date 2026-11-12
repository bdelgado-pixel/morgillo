"use client";
import { useEffect, useState } from "react";
import type { Campaign } from "@/types/content";
import { liveCampaigns, publicBackendUrl } from "@/lib/static-runtime";
import Campaigns from "./Campaigns";

export default function CampaignFeed({initial,serverNow,placement}: {
  initial:Campaign[];serverNow:string;placement:"home"|"popup";
}) {
  const staticExport = process.env.NEXT_PUBLIC_STATIC_EXPORT === "true";
  // A generated page must never reset the visitor's clock to the date it was built.
  const [data,setData] = useState({campaigns:initial,serverNow:staticExport ? "" : serverNow});
  useEffect(()=>{
    const controller=new AbortController();
    let busy=false, backend="", loadedConfig=false;
    async function refresh() {
      if(busy)return;
      busy=true;
      try {
        if(staticExport && !loadedConfig){
          const response=await fetch("/morgillo-config.json",{cache:"no-store",signal:controller.signal});
          if(!response.ok)return;
          const config=await response.json();backend=publicBackendUrl(config.backendUrl, ["localhost","127.0.0.1"].includes(window.location.hostname));loadedConfig=true;
        }
        if(staticExport && !backend)return;
        const response=await fetch(staticExport ? `${backend}/api/campaigns/` : "/api/campaigns/",{
          cache:"no-store",credentials:"omit",signal:controller.signal,
        });
        if(!response.ok)return;
        const next=await response.json();
        if(Array.isArray(next.campaigns)&&typeof next.serverNow==="string"){
          setData({campaigns:staticExport ? liveCampaigns(next.campaigns,backend) : next.campaigns,serverNow:next.serverNow});
        }
      } catch { /* The exported campaign copy remains usable during a network outage. */ }
      finally{busy=false;}
    }
    void refresh();const timer=setInterval(refresh,30000);
    return()=>{controller.abort();clearInterval(timer);};
  },[staticExport]);
  return <Campaigns campaigns={data.campaigns} serverNow={data.serverNow} placement={placement}/>;
}
