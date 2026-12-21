import type { Metadata } from "next";
import { getArticles, getEvents, getCampaigns, getContent } from "@/lib/content";
import NovedadesHub from "@/components/novedades/NovedadesHub";

export const metadata: Metadata = {
  title: "Novedades | Morgillo",
  description:
    "Promociones, noticias y eventos de Morgillo: maquinaria agrícola y de construcción en Perú.",
  alternates: { canonical: "/novedades/" },
};

export default async function NovedadesPage() {
  const [articles, events, campaigns, content] = await Promise.all([
    getArticles(),
    getEvents(),
    getCampaigns(),
    getContent(),
  ]);

  const initial = {
    articles: articles.filter((a) => a.published),
    events: events.filter((e) => e.published),
    campaigns: campaigns.filter((c) => c.active),
    serverNow: content.serverNow,
  };

  return (
    <main className="mg-page morgillo-container">
      <NovedadesHub initial={initial} />
    </main>
  );
}
