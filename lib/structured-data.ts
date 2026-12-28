import type { SiteSettings } from "../types/content";

function publicUrl(value: string, base: string) {
  try {
    const url = new URL(value, base);
    return ["https:", "http:"].includes(url.protocol) && !url.username && !url.password
      ? url.href : undefined;
  } catch { return undefined; }
}

export function organizationData(site: SiteSettings) {
  const url = new URL("/", site.url).href;
  return {
    "@context": "https://schema.org",
    "@type": "Organization",
    "@id": `${url}#organization`,
    name: site.name,
    url,
    logo: site.logo ? publicUrl(site.logo, url) : undefined,
    description: site.companyDescription || site.seoDescription,
    telephone: site.phone || undefined,
    email: site.email || undefined,
    address: site.address || undefined,
    sameAs: site.social.map(item => publicUrl(item.href, url)).filter(Boolean),
  };
}

export function breadcrumbData(base: string, items: { name: string; path: string }[]) {
  return {
    "@context": "https://schema.org",
    "@type": "BreadcrumbList",
    itemListElement: items.map((item, index) => ({
      "@type": "ListItem",
      position: index + 1,
      name: item.name,
      item: new URL(item.path, base).href,
    })),
  };
}

// CMS text must not be able to close the JSON-LD script element.
export function serializeStructuredData(data: unknown) {
  return JSON.stringify(data).replace(/</g, "\\u003c");
}
