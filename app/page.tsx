import VideoHero from "@/components/home/VideoHero";
import StructuredData from "@/components/StructuredData";
import { organizationData } from "@/lib/structured-data";
import MachineryAdvisor from "@/components/home/MachineryAdvisor";
import { getContactNumbers } from "@/lib/contact";
import WorkBrands from "@/components/home/WorkBrands";
import ServiceHelp from "@/components/home/ServiceHelp";
import CompanySection from "@/components/home/CompanySection";
import HomeContact from "@/components/home/HomeContact";
import NewsSection from "@/components/home/NewsSection";
import CustomerGallery from "@/components/home/CustomerGallery";

import CampaignFeed from "@/components/campaigns/CampaignFeed";

import {
  getArticles,
  getBrands,
  getCampaigns,
  getContent,
  getProducts,
} from "@/lib/content";


export const metadata = {
  alternates: {
    canonical: "/",
  },
};


export default async function Home() {
  const [
    products,
    brands,
    campaigns,
    articles,
  ] =
    await Promise.all([
      getProducts(),
      getBrands(),
      getCampaigns(),
      getArticles(),
    ]);


  const content =
    await getContent();


  return (
    <main>
      <StructuredData data={organizationData(content.site)} />
      <VideoHero />

      <MachineryAdvisor
        products={products.map(({ slug, name, category }) => ({ slug, name, category }))}
        salesPhone={getContactNumbers(content.site).ventas}
      />

      <WorkBrands brands={brands} products={products} />

      <CompanySection />

      <ServiceHelp site={content.site} />

      <CampaignFeed
        initial={
          campaigns
        }
        serverNow={
          content.serverNow
        }
        placement="home"
      />

      <CustomerGallery />

      {articles.length > 0 && <NewsSection articles={articles} />}

      <HomeContact site={content.site} />
    </main>
  );
}                                                                                                                                                           
