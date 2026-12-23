"use client";

import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";
import { createPortal } from "react-dom";
import { ArrowUpRight, Check, X } from "lucide-react";
import { submitQuote, type QuotePayload } from "@/lib/quote";
import { prepareQuoteConfirmation, QUOTE_CONFIRMATION_PATH } from "@/lib/quote-confirmation";
import styles from "./QuoteButton.module.css";

type Tipo = "persona" | "empresa";

export default function QuoteButton({ maquina, modelo, variant = "card", label }: { maquina: string; modelo: string; variant?: "card" | "page"; label?: string }) {
  const [abierto, setAbierto] = useState(false);
  const [tipo, setTipo] = useState<Tipo>("persona");
  const [enviando, setEnviando] = useState(false);
  const [error, setError] = useState("");
  const [listo, setListo] = useState(false);
  const [aviso, setAviso] = useState("");
  const modal = useRef<HTMLDivElement>(null);
  const pending = useRef(false);
  const session = useRef(0);
  const equipment = modelo && !maquina.toLowerCase().includes(modelo.toLowerCase()) ? `${maquina} · ${modelo}` : maquina;

  const cerrar = useCallback(() => {
    session.current++;
    setAbierto(false);
    setError("");
    setListo(false);
    setAviso("");
    setTipo("persona");
  }, []);

  useEffect(() => {
    if (!abierto) return;
    const previous = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    const overflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    modal.current?.querySelector<HTMLButtonElement>("button")?.focus();
    function keyboard(event: KeyboardEvent) {
      if (event.key === "Escape") { event.preventDefault(); cerrar(); return; }
      if (event.key !== "Tab") return;
      const fields = Array.from(modal.current?.querySelectorAll<HTMLElement>(
        'button:not([disabled]), input:not([disabled]):not([tabindex="-1"]), select:not([disabled]), textarea:not([disabled]), a[href], [tabindex="0"]'
      ) || []).filter(element => element.getClientRects().length > 0);
      const first = fields[0], last = fields.at(-1);
      if (event.shiftKey && (document.activeElement === first || !modal.current?.contains(document.activeElement))) {
        event.preventDefault(); last?.focus();
      } else if (!event.shiftKey && (document.activeElement === last || !modal.current?.contains(document.activeElement))) {
        event.preventDefault(); first?.focus();
      }
    }
    document.addEventListener("keydown", keyboard);
    return () => {
      document.removeEventListener("keydown", keyboard);
      document.body.style.overflow = overflow;
      previous?.focus();
    };
  }, [abierto, cerrar]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (pending.current) return;
    const f = new FormData(event.currentTarget);
    const t = (f.get("website") || "").toString(); // honeypot
    const nombre = (f.get("nombre") || "").toString().trim();
    const celular = (f.get("celular") || "").toString().replace(/\D/g, "");
    const ciudad = (f.get("ciudad") || "").toString().trim();
    const direccion = (f.get("direccion") || "").toString().trim();
    const correo = (f.get("correo") || "").toString().trim();
    const documento = (f.get("documento") || "").toString().replace(/\D/g, "");
    const empresa = (f.get("empresa") || "").toString().trim();
    const empresaRuc = (f.get("empresa_ruc") || "").toString().replace(/\D/g, "");
    const cargo = (f.get("cargo") || "").toString().trim();

    if (nombre.length < 2) return setError("Escribe tu nombre completo.");
    if (!/^9\d{8}$/.test(celular)) return setError("El celular debe tener 9 dígitos y empezar con 9.");
    if (ciudad.length < 2) return setError("Indica tu ciudad.");
    if (direccion.length < 2) return setError("Indica tu dirección.");
    if (tipo === "persona") {
      if (documento.length < 8 || documento.length > 11) return setError("Ingresa un DNI o RUC válido.");
    } else {
      if (empresa.length < 2) return setError("Ingresa la razón social de la empresa.");
      if (empresaRuc.length !== 11 || !["10", "15", "16", "17", "20"].includes(empresaRuc.slice(0, 2)))
        return setError("El RUC de la empresa debe tener 11 dígitos y empezar con 10, 15, 16, 17 o 20.");
      if (cargo.length < 2) return setError("Indica tu cargo en la empresa.");
    }

    const payload: QuotePayload = {
      nombre, celular, ciudad, direccion, correo,
      maquina, modelo,
      origen: `Cotizador web · ${equipment} · ${tipo === "empresa" ? "Empresa" : "Persona"}`,
      documento: tipo === "persona" ? documento : "",
      empresa: tipo === "empresa" ? empresa : "",
      empresa_ruc: tipo === "empresa" ? empresaRuc : "",
      cargo: tipo === "empresa" ? cargo : "",
      website: t,
      consentimiento: true,
    };

    const requestSession = session.current;
    pending.current = true;
    setEnviando(true);
    setError("");
    setAviso("");
    try {
      const r = await submitQuote(payload);
      if (session.current !== requestSession) return;
      if (r.ok) {
        if (r.duplicado) { setAviso(r.aviso || "Ya recibimos tu consulta. En breve un asesor se comunicará contigo."); setListo(true); }
        else if (prepareQuoteConfirmation()) window.location.assign(QUOTE_CONFIRMATION_PATH);
        else setListo(true);
      }
      else setError(r.error || "No se pudo enviar. Intenta de nuevo.");
    } finally {
      pending.current = false;
      setEnviando(false);
    }
  }

  return (
    <>
      <button type="button" className={variant === "page" ? "button button-red" : styles.trigger} onClick={() => setAbierto(true)}>
        {label ?? (variant === "page" ? "Solicitar cotización" : "Cotizar")} <ArrowUpRight size={17} aria-hidden="true" />
      </button>

      {abierto && createPortal(
        <div className={styles.overlay} role="dialog" aria-modal="true" aria-label={`Cotizar ${maquina}`} onMouseDown={cerrar}>
          <div ref={modal} className={styles.modal} onMouseDown={(e) => e.stopPropagation()}>
            <button type="button" className={styles.close} onClick={cerrar} aria-label="Cerrar">
              <X size={20} />
            </button>

            {listo ? (
              <div className={styles.done} role="status">
                <span className={styles.doneIcon}><Check size={28} /></span>
                <h3>{aviso ? "Ya recibimos tu consulta" : "¡Solicitud enviada!"}</h3>
                {aviso
                  ? <p>{aviso}</p>
                  : <p>Un asesor de Morgillo te contactará pronto con tu cotización de <strong>{maquina}</strong>.</p>}
                <button type="button" className={styles.submit} onClick={cerrar}>Cerrar</button>
              </div>
            ) : (
              <form className={styles.form} onSubmit={handleSubmit}>
                <h3 className={styles.heading}>Cotizar</h3>
                <p className={styles.sub}>{equipment}</p>

                <div className={styles.toggle} role="tablist" aria-label="A nombre de">
                  <button type="button" role="tab" aria-selected={tipo === "persona"}
                    className={tipo === "persona" ? styles.tabOn : styles.tab} onClick={() => setTipo("persona")}>Persona</button>
                  <button type="button" role="tab" aria-selected={tipo === "empresa"}
                    className={tipo === "empresa" ? styles.tabOn : styles.tab} onClick={() => setTipo("empresa")}>Empresa</button>
                </div>

                {/* Honeypot anti-spam (oculto) */}
                <input type="text" name="website" tabIndex={-1} autoComplete="off" className={styles.hp} aria-hidden="true" />

                {tipo === "persona" ? (
                  <div className={styles.grid}>
                    <label className={styles.field}><span>Nombre completo *</span><input name="nombre" required maxLength={100} /></label>
                    <label className={styles.field}><span>DNI o RUC *</span><input name="documento" required inputMode="numeric" maxLength={11} /></label>
                  </div>
                ) : (
                  <div className={styles.grid}>
                    <label className={styles.field}><span>Razón social *</span><input name="empresa" required maxLength={180} /></label>
                    <label className={styles.field}><span>RUC *</span><input name="empresa_ruc" required inputMode="numeric" maxLength={11} /></label>
                    <label className={styles.field}><span>Persona de contacto *</span><input name="nombre" required maxLength={100} /></label>
                    <label className={styles.field}><span>Cargo *</span><input name="cargo" required maxLength={120} /></label>
                  </div>
                )}

                <div className={styles.grid}>
                  <label className={styles.field}><span>Celular *</span><input name="celular" required inputMode="numeric" maxLength={9} placeholder="9XXXXXXXX" /></label>
                  <label className={styles.field}><span>Ciudad *</span><input name="ciudad" required maxLength={100} /></label>
                  <label className={`${styles.field} ${styles.full}`}><span>Dirección *</span><input name="direccion" required maxLength={300} /></label>
                  <label className={`${styles.field} ${styles.full}`}><span>Correo (opcional)</span><input name="correo" type="email" maxLength={254} /></label>
                </div>

                {error && <p className={styles.error} role="alert">{error}</p>}
                <p className={styles.consent}>Al enviar, autorizas que Morgillo te contacte para atender tu solicitud.</p>

                <button type="submit" className={styles.submit} disabled={enviando}>
                  {enviando ? "Enviando…" : "Enviar solicitud"}
                </button>
              </form>
            )}
          </div>
        </div>, document.body
      )}
    </>
  );
}
