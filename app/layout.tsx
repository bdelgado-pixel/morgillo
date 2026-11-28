
import type { Metadata } from "next";

import "./globals.css";

import InteractionMetrics from "@/components/InteractionMetrics";
import Header from "@/components/layout/Header";
import Footer from "@/components/layout/Footer";
import LocationsProvider from "@/components/locations/LocationsProvider";
import CampaignFeed from "@/components/campaigns/CampaignFeed";
import WhatsAppButton from "@/components/WhatsAppButton";
import CompareBar from "@/components/catalog/CompareBar";
import { getContactNumbers } from "@/lib/contact";

import {
  getContent,
  getSite,
} from "@/lib/content";

export const dynamic = "force-static";

/* =========================================================
   METADATA GLOBAL
========================================================= */

export async function generateMetadata(): Promise<Metadata> {
  const site = await getSite();

  return {
    /*
     * Las páginas internas ya definen:
     *
     * "Maquinaria | Morgillo"
     * "Servicios | Morgillo"
     *
     * No usamos title.template para evitar
     * títulos duplicados.
     */

    title:
      `${site.name} | Maquinaria agrícola y de construcción`,

    description:
      site.seoDescription,

    metadataBase:
      new URL(site.url),

    openGraph: {
      type: "website",

      locale: "es_PE",

      siteName: site.name,

      images: [
        site.heroImage ||
          "/images/hero-morgillo.webp",
      ],
    },
  };
}

/* =========================================================
   ROOT LAYOUT
========================================================= */

export default async function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const content = await getContent();

  return (
    <html
      lang="es"
      style={{ colorScheme: "light" }}
      suppressHydrationWarning
    >
      <body>
        <InteractionMetrics />
        <LocationsProvider initial={content.locations}>

        {/* ACCESSIBILITY */}

        <a
          className="skip-link"
          href="#contenido"
        >
          Saltar al contenido
        </a>

        {/* HEADER GLOBAL */}

        <Header
          hasNews={content.articles.some(article => article.published)}
          site={content.site}
          categories={content.categories}
          brands={content.brands.filter(
            (brand) =>
              brand.primary !== false,
          )}
        />

        {/*
         * No usamos <main> aquí.
         * Cada página tiene su propio <main>.
         * Evitamos elementos main anidados.
         */}

        <div
          id="contenido"
          tabIndex={-1}
        >
          {children}
        </div>

        {/* FOOTER GLOBAL */}

        <Footer site={content.site} />

        {/* CAMPAIGN POPUP GLOBAL */}

        <CampaignFeed
          initial={content.campaigns}
          serverNow={content.serverNow}
          placement="popup"
        />

        {/* =====================================
            WHATSAPP FLOTANTE MORGILLO
        ===================================== */}

        <WhatsAppButton numbers={getContactNumbers(content.site)} />

        {/* EQUIPOS ELEGIDOS PARA COMPARAR */}

        <CompareBar items={content.products.map(p => ({ id: p.id, name: p.name, image: p.images[0]?.url }))} />
        </LocationsProvider>

      <script defer src="/morgillo-editor-runtime.js" />
      </body>
    </html>
  );
}
