import { publicBackendUrl } from "./static-runtime";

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
  return (endpoint ??= fetch("/morgillo-config.json", { cache: "no-store" })
    .then((r) => r.json())
    .then((c: { backendUrl?: string }) => {
      const base = publicBackendUrl(c.backendUrl, ["localhost", "127.0.0.1"].includes(location.hostname));
      return base ? `${base}/api/cotizar-web/` : "";
    })
    .catch(() => ""));
}

export async function submitQuote(data: QuotePayload): Promise<{ ok: boolean; error?: string }> {
  const url = await quoteEndpoint();
  if (!url) return { ok: false, error: "El servicio no está disponible ahora. Escríbenos por WhatsApp." };
  try {
    const res = await fetch(url, {
      method: "POST",
      body: JSON.stringify(data),
      headers: { "Content-Type": "text/plain" },
      credentials: "omit",
    });
    if (res.status === 201) return { ok: true };
    const j = (await res.json().catch(() => ({}))) as { error?: string };
    return { ok: false, error: j.error || "No se pudo enviar tu solicitud. Intenta de nuevo." };
  } catch {
    return { ok: false, error: "No se pudo conectar. Revisa tu conexión e intenta de nuevo." };
  }
}
