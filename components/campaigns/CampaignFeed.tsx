"use client";
import { useEffect, useState } from "react";
import type { Campaign } from "@/types/content";
import { subscribeCampaigns } from "@/lib/live-data";
import Campaigns from "./Campaigns";

export default function CampaignFeed({initial,serverNow,placement}: {
  initial:Campaign[];serverNow:string;placement:"home"|"popup";
}) {
  const staticExport = process.env.NEXT_PUBLIC_STATIC_EXPORT === "true";
  // A generated page must never reset the visitor's clock to the date it was built.
  const [data,setData] = useState({campaigns:initial,serverNow:staticExport ? "" : serverNow});
  useEffect(() => subscribeCampaigns(staticExport, setData), [staticExport]);
  return <Campaigns campaigns={data.campaigns} serverNow={data.serverNow} placement={placement}/>;
}
