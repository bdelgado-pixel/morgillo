import type { Campaign } from "@/types/content";

export function publicBackendUrl(value: unknown, allowLocal = false) {
  if (typeof value !== "string" || !value.trim()) return "";
  try {
    const url = new URL(value);
    const local = allowLocal && url.protocol === "http:" && ["localhost", "127.0.0.1"].includes(url.hostname);
    if ((!local && url.protocol !== "https:") || url.username || url.password || url.pathname !== "/" || url.search || url.hash) return "";
    return url.origin;
  } catch { return ""; }
}

export function liveCampaigns(campaigns: Campaign[], backend: string): Campaign[] {
  const image = (value: string) => /^\/cms-media\/[\da-f-]{36}\/?$/i.test(value)
    ? `${backend}/api/media/${value.split("/")[2]}/` : value;
  return campaigns.map(campaign => ({...campaign,desktopImage:image(campaign.desktopImage),mobileImage:image(campaign.mobileImage)}));
}

export function campaignPath(value: string) {
  return value.split(/[?#]/,1)[0].replace(/\/+$/, "") || "/";
}
