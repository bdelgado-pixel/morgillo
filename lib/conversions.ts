type Conversion =
  | { name: "generate_lead"; method: "web_quote" }
  | { name: "whatsapp_click"; method: "whatsapp"; area: string; source: string };

// Only fixed event metadata: never send form fields or WhatsApp message URLs.
export function trackConversion(event: Conversion) {
  try {
    if (typeof window === "undefined" ||
      ("globalPrivacyControl" in navigator && navigator.globalPrivacyControl) ||
      navigator.doNotTrack === "1") return;
    const analytics = window as Window & {
      gtag?: (command: string, name: string, parameters: Record<string, string>) => void;
    };
    const parameters: Record<string, string> = { method: event.method, transport_type: "beacon" };
    if (event.name === "whatsapp_click") {
      parameters.contact_area = event.area;
      parameters.contact_source = event.source;
    }
    analytics.gtag?.("event", event.name, parameters);
  } catch { /* Analytics must never interrupt a quote or contact. */ }
}
