import { publicBackendUrl } from "./static-runtime";
import { trackConversion } from "./conversions";

export type QuotePayload = {
  nombre: string;
  celular: string;
  ciudad: string;
  direccion: string;
  maquina: string;
  modelo: string;
  origen: string;
  documento?: string;
  empresa?: string;
  empresa_ruc?: string;
  cargo?: string;
  correo?: string;
  website?: string; // honeypot
  consentimiento: true;
};

let endpoint: Promise<string> | undefined;

function quoteEndpoint() {
  return (endpoint ??= fetch("/morgillo-config.json", { cache: "no-store", signal: AbortSignal.timeout(8000) })
    .then((r) => r.json())
    .then((c: { backendUrl?: string }) => {
      const base = publicBackendUrl(c.backendUrl, ["localhost", "127.0.0.1"].includes(location.hostname));
      return base ? `${base}/api/cotizar-web/` : "";
    })
    .then(url => {
      if (!url) endpoint = undefined;
      return url;
    })
    .catch(() => { endpoint = undefined; return ""; }));
}

export async function submitQuote(data: QuotePayload): Promise<{ ok: boolean; error?: string; duplicado?: boolean; aviso?: string }> {
  const url = await quoteEndpoint();
  if (!url) return { ok: false, error: "El servicio no está disponible ahora. Escríbenos por WhatsApp." };
  try {
    const res = await fetch(url, {
      method: "POST",
      body: JSON.stringify(data),
      headers: { "Content-Type": "text/plain" },
      credentials: "omit",
      signal: AbortSignal.timeout(15000),
    });
    if (res.status === 201) {
      trackConversion({ name: "generate_lead", method: "web_quote" });
      return { ok: true };
    }
    const j = (await res.json().catch(() => ({}))) as { error?: string; duplicado?: boolean; mensaje?: string };
    if (res.status === 200 && j.duplicado) {
      return { ok: true, duplicado: true, aviso: j.mensaje || "Ya recibimos tu consulta. En breve un asesor se comunicará contigo." };
    }
    return { ok: false, error: j.error || "No se pudo enviar tu solicitud. Intenta de nuevo." };
  } catch {
    return { ok: false, error: "No se pudo conectar. Revisa tu conexión e intenta de nuevo." };
  }
}
