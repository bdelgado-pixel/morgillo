# Medición comercial

## Corrección aplicada el 15/12/2026

La inspección de reglas de Analytics encontró un evento personalizado llamado
`generate_lead` generado cuando `event_name = page_view` y `page_path` empieza
por `/contact`. Esa regla clasifica visitas como prospectos y es independiente
del envío confirmado del formulario.

Se cambió únicamente su nombre a `contact_page_view`, manteniendo las condiciones
y la copia de parámetros. Guardado confirmado en la lista de eventos personalizados
del flujo G-NDVPKNY5RF. No se eliminó la regla ni se modificaron datos históricos.
`generate_lead` conserva la finalidad de solicitud confirmada del frontend.

Los conteos históricos de generate_lead pueden contener visitas a contacto: no
presentarlos como cantidad de cotizaciones. Registrar esta fecha como cambio de
medición y evaluar los datos nuevos después de que se propague la configuración.

## Verificado en la cuenta existente

Propiedad: **Morgillo Web**, ID 564286718. Flujo «Morgillo | Sitio Web Oficial»,
ID 16335321696. Etiqueta G-NDVPKNY5RF, coincidente con el sitio. La interfaz
confirma recogida de datos en las últimas 48 horas.

`generate_lead` ya está marcado como evento clave y muestra ese flujo activo.
No fue necesario crear otra propiedad, etiqueta o evento clave. También existen
`qualify_lead` y `close_convert_lead`, sin datos de flujo detectados en la lista:
no interpretarlos como un embudo comercial ya integrado con el CRM.

En la lista de eventos recientes consultada no aparecía `whatsapp_click`. El
frontend incorpora su envío, comprobado con pruebas aisladas; queda confirmar la
recepción desde la última versión desplegada. No se equipara a una solicitud de
cotización ni se atribuyen los conteos históricos al código recién publicado.

## Lectura de resultados

- `generate_lead`: en el frontend actual se emite después de la respuesta HTTP
  201 del servicio de cotización. Las pruebas simuladas comprueban que 200, 400,
  500 y desconexión no generan ese evento desde esa función.
- `whatsapp_click`: intención de contacto. Puede haber clic sin conversación.
- `form_submit`: interacción automática; no usar como prueba de aceptación por Django.
- Ventas y cotizaciones comerciales: contrastar con el CRM, no inferirlas de visitas.

Los enlaces del kit llevan `utm_source`, `utm_medium`, `utm_campaign` y
`utm_content`. En Analytics, usar Adquisición de tráfico y las dimensiones de
fuente/medio/campaña de sesión. Separar el evento generate_lead del resto de
eventos clave y registrar el periodo completo.

La etiqueta figura con URL de flujo https://www.morgillo.pe; el sitio canónico
publicado es https://morgillo.pe. Compartir siempre el dominio canónico. No se
cambió la URL del flujo ni se creó una etiqueta duplicada.

## Prueba real pendiente

Una solicitud comercial coordinada debe aparecer en el CRM y en Analytics.
Un clic de WhatsApp debe mostrar el evento específico, sin obligar a enviar un
mensaje. Excluir tráfico con controles de privacidad activos de la expectativa
de Analytics: la ausencia de medición no demuestra ausencia de consultas.

No se generaron prospectos ficticios ni mensajes a clientes durante esta tarea.

Referencias: [eventos clave](https://support.google.com/analytics/answer/13128484?hl=es)
y [parámetros de campaña](https://support.google.com/analytics/answer/10917952?hl=es).
