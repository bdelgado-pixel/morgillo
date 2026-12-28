# Actualización final: HD100 Pro

Entrega `eeeb7eb` subida a GitHub el 15/12/2026. Incluye producto y guía HD100 Pro, PDF e imagen de configuración 2026. El HD100 anterior se conserva como borrador. `articulos-cms-publicados.json` refleja los artículos actuales; el archivo de borradores anterior está vacío para evitar reimportarlo.

El proveedor debe desplegar la última versión de main. El texto siguiente contiene el registro de las comprobaciones anteriores; consultar el informe actualizado en `../seo/paquete-captacion-2026-12-15.md`.

# Captación Morgillo: material y estado real

## Paquete editorial completado

Las tres guías se guardaron el 15/12/2026 en Django como novedades publicadas
2, 3 y 4, reutilizando las imágenes de biblioteca de sus equipos. Se verificaron
desde el API y se incorporaron a la exportación estática final con sus enlaces.
`articulos-cms-borradores.json` conserva la referencia de redacción inicial; no
debe importarse de nuevo ni interpretarse como el estado actual del CMS.

La nueva `/cotizacion-enviada/` también está implementada y validada. El dominio
mostrará el conjunto después de que el proveedor publique la entrega final.
Ver `../seo/paquete-captacion-2026-12-15.md` para el alcance y las pruebas.

## Continuación del 15/12/2026

- Teléfono correcto confirmado por el usuario: 994 974 243. Cambio enviado al
  perfil gestionado de Maps; pendiente de revisión de Google.
- Corregida una regla antigua de Analytics que generaba `generate_lead` desde
  visitas a contacto. Ahora se llama `contact_page_view`. Ver `medicion.md`.
- Dominio: 55 comprobaciones de redirecciones y PDF pasan. Sin embargo, la
  comparación con la exportación final confirma que el hosting aún no sirve
  todos los cambios de `3d7fdfb`: marcas no muestra h1 y mantenimiento/evento
  todavía no muestran canónica. No hace falta otro push; falta publicar esa entrega.
- Sigue pendiente identificar cuál pin de Tarapoto corresponde al local actual.

Evidencia técnica: `output/full-audit/live-final-2026-12-15.json` y
`output/performance/live-publication-check.json`. La revisión no envió formularios
comerciales ni mensajes, ni publicó los borradores editoriales.

Preparado el 14/12/2026. Objetivo: consultas útiles, cotizaciones y ventas de
maquinaria. Este kit es local; no cambia diseño, productos, medios o backend.
No requiere un despliegue adicional del proveedor.

## Qué está preparado

- `enlaces-medibles.csv`: 33 enlaces, seis canales sociales/mensajería y nueve
  destinos de sedes. Cada destino existe en la exportación. Utilizar estos enlaces
  al difundir contenido fuera de la web; conservar los enlaces internos normales.
- `publicaciones.md` y `publicaciones-4-semanas.csv`: 12 piezas ordenadas en cuatro
  semanas, con texto, CTA, destino y fotografía existente. Son textos listos para
  usar; no se publicaron ni se programaron en las cuentas sociales.
- Tres guías de modelos: M108S, SK210 y HD100. Datos contrastados con la copia del
  CMS; sin precios, disponibilidad o condiciones comerciales inventadas.
- `articulos-cms-borradores.json`: referencia con los campos reales de `Article`,
  todos sin publicar. No es un importador ni presupone una API de escritura.
  Para usar imágenes en Django, seleccionar el recurso original del CMS: las rutas
  `/cms-assets/` corresponden a la exportación del frontend.
- `sedes-para-verificar.csv`: 11 registros del CMS. Nueve sedes de atención por
  verificar; Lima está clasificada como almacén y Bellavista está en construcción.
- `seguimiento-comercial.md` y CSV vacío: procedimiento y plantilla opcional para
  registrar resultados. Aprovechar el CRM existente como registro principal.
- `maps-y-directorios.md`: fichas públicas encontradas, diferencias y texto propuesto.
- `medicion.md`: criterios para medir cotizaciones y WhatsApp sin confundirlos.

## Prioridad comercial basada en datos existentes

La exportación de Search Console revisada tiene 930 impresiones para Kubota,
207 para la SK210 y 111 para el M108S. La consulta «retroexcavadora bull hd 100»
tiene 35 impresiones. Son datos históricos de la muestra, no estimaciones de
demanda futura ni previsiones de ventas. El detalle y periodo se conservan en
`../seo/rendimiento-2026-12-14.md`.

## Orden de uso

1. Resolver cuál es el perfil y pin real de Tarapoto antes de editar Maps.
2. Distribuir las piezas de la primera semana con sus enlaces medibles.
3. Atender cada consulta en el CRM y registrar su siguiente acción comercial.
4. Publicar las guías mediante el flujo editorial existente de Django cuando se
   decida incorporarlas. Al ser páginas estáticas, su aparición como nuevas URLs
   requiere la actualización habitual de contenido/compilación; no están desplegadas.
5. Revisar semanalmente leads confirmados, conversaciones reales y cotizaciones.
   Comparar periodos completos de 28 días para SEO; anotar fecha de publicación.

Los ajustes de Maps y la difusión pública siguen pendientes. La confirmación de
local y teléfono es necesaria para evitar enviar clientes a una ubicación equivocada.
No se han contactado clientes ni se han modificado sus registros.

Abrir `index.html` para navegar por los archivos y copiar los enlaces.
