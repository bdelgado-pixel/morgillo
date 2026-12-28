# Auditoría final del frontend — 14 de diciembre de 2026

## Alcance y cambios

Se conserva el diseño, contenido de productos, medios y backend. La publicación
usa la copia preparada del CMS y `node scripts/build-static.mjs --use-prepared`.

- Añadidas canónicas de cuatro servicios y del evento publicado. Sus descripciones
  proceden del CMS. Descripciones editoriales de marcas, contacto y listados.
- Un encabezado principal accesible en el listado de marcas, sin cambio visual.
- Cotizador con portal para evitar recortes y contextos de apilamiento de tarjetas,
  por encima del asistente; bloqueo de desplazamiento, foco y cierre con Escape.
- Protección contra doble envío y respuestas antiguas tras cerrar/reabrir.
- Límites de espera de configuración y envío; reintento si falla la configuración.
- Corregidos desbordamientos de la foto de Empresa y títulos largos en pantallas
  pequeñas; no se sustituyeron imágenes ni datos de productos.

## Evidencia

- 54 documentos HTML y 181 referencias internas: cero archivos/enlaces rotos.
- Las 43 URLs del sitemap tienen título, descripción, canónica coincidente y un h1.
- 45 rutas × 13 tamaños = 585 comprobaciones sin desbordamientos, imágenes rotas,
  errores no controlados ni respuestas locales de error inesperadas.
  Anchos: 320, 360, 375, 390, 430, 768, 820, 1024, 1280, 1366, 1440, 1920 y 2560.
- Diez comprobaciones del cotizador: persona, empresa, doble envío, error,
  desconexión, reapertura, foco, Escape y eventos sin datos personales. Todas pasan.
  Se simularon las respuestas; no se crearon solicitudes comerciales en Django.
- Diez comprobaciones de navegación: URLs compartibles, búsqueda vacía y limpieza,
  comparación limitada a tres, tabla, galería, menú móvil y navegación al catálogo.
- Dominio: 55 comprobaciones pasan para redirecciones, consultas conservadas,
  documentos PDF y URLs que deben seguir devolviendo 404.
- API pública de campañas y sedes: HTTP 200 JSON y CORS permite morgillo.pe.
- 43 pruebas automatizadas aprobadas. TypeScript sin errores. Lint sin errores;
  tres advertencias preexistentes en el runtime del editor.
- Compilación estática completa; 51 alias de segmentos y 23 redirecciones
  adicionales verificados por el proceso de compilación.

Artefactos reproducibles de esta revisión en `output/full-audit/` (no publicar).

## Publicación y límites

El proveedor debe publicar el último commit de main de la carpeta de publicación
en una sola actualización. Los resultados públicos anteriores verifican lo que
ya estaba desplegado; los ajustes finales se verificaron en la exportación local.
Después del despliegue se puede confirmar esta entrega desde el dominio, sin
necesidad de otro cambio si coincide con el paquete validado.

No se probó la recepción de una cotización real por el personal comercial ni la
configuración privada de eventos clave de GA4. No se garantiza indexación ni
posicionamiento: Search Console y las métricas de campo tardan en reflejar cambios.
No hubo revisión funcional del backend ni de herramientas comerciales privadas.
