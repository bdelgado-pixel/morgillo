"use client";

import { useSyncExternalStore } from "react";

const subscribe = () => () => {};
const snapshot = () => document.documentElement.dataset.quoteConfirmed === "true";
const serverSnapshot = () => false;

export default function Confirmation() {
  const confirmed = useSyncExternalStore(subscribe, snapshot, serverSnapshot);
  return <div role="status">
    <h1 className="mg-title">{confirmed ? "Solicitud recibida" : "Estado de tu solicitud"}</h1>
    <p style={{ marginTop: 20, maxWidth: 680, lineHeight: 1.7 }}>{confirmed
      ? "Recibimos tu solicitud de cotización. El equipo comercial revisará la información y se comunicará contigo por los datos de contacto que proporcionaste."
      : "La confirmación se muestra después de enviar correctamente el formulario de cotización. Si ya enviaste tu solicitud, puedes continuar con el equipo comercial."}</p>
    {confirmed && <p style={{ marginTop: 12 }}>El precio, la configuración y la disponibilidad se confirmarán en la propuesta comercial.</p>}
  </div>;
}
