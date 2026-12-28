import type { Metadata } from "next";
import Link from "next/link";
import Confirmation from "./Confirmation";

export const metadata: Metadata = {
  title: "Solicitud recibida | Morgillo",
  robots: { index: false, follow: true },
  alternates: { canonical: "/cotizacion-enviada/" },
};

export default function QuoteConfirmationPage() {
  return <main className="mg-page morgillo-container">
    <Confirmation />
    <p style={{ marginTop: 24 }}><Link href="/maquinaria/" className="button button-red">Volver al catálogo</Link></p>
    <p style={{ marginTop: 16 }}><Link href="/contacto/">Ver sedes y canales de atención</Link></p>
  </main>;
}
