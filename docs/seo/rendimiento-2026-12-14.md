# Morgillo: oportunidades de búsqueda y cotización

Revisión directa de Google Search Console el 14/12/2026, propiedad
https://morgillo.pe/, búsqueda Web, periodo seleccionado «3 meses», sin filtro de
país. El gráfico disponible abarca del 17/10/2026 al 12/12/2026.

Fuente: https://search.google.com/search-console/performance/search-analytics?resource_id=https%3A%2F%2Fmorgillo.pe%2F

Son datos históricos anteriores a la publicación pendiente del proveedor.
No permiten medir todavía el efecto del commit SEO `2d5451f`.

## Referencia inicial

| Indicador | Resultado |
| --- | ---: |
| Clics desde Google | 607 |
| Impresiones | 7.757 |
| CTR medio | 7,8 % |
| Posición media | 6,6 |
| Clics desde Perú | 523 (86,2 % del total) |
| Consultas visibles revisadas | 420 |
| URLs con métricas revisadas | 122 |

Las consultas visibles suman 214 clics y 2.535 impresiones, inferiores a los
totales del gráfico. No se debe extrapolar su distribución al tráfico completo.
Los resultados por página y consulta pueden usar agregaciones diferentes.
La posición es una media histórica, no una posición fija en Google.
Los clics no equivalen a prospectos, solicitudes de cotización ni ventas.

## Búsquedas que merecen prioridad

| Consulta | Clics | Impresiones | CTR | Posición media |
| --- | ---: | ---: | ---: | ---: |
| kubota peru | 3 | 243 | 1,2 % | 5,5 |
| kubota | 3 | 212 | 1,4 % | 8,1 |
| kobelco | 4 | 143 | 2,8 % | 5,4 |
| tractor kubota | 2 | 82 | 2,4 % | 4,5 |
| kobelco excavadora | 0 | 61 | 0 % | 3,1 |
| kubota tractor | 0 | 61 | 0 % | 7,0 |
| kubota tarapoto | 3 | 50 | 6,0 % | 2,2 |
| excavadora kobelco | 0 | 40 | 0 % | 3,6 |
| retroexcavadora bull hd 100 | 0 | 35 | 0 % | 5,5 |
| retroexcavadora bull | 4 | 34 | 11,8 % | 5,1 |
| kobelco peru | 7 | 32 | 21,9 % | 1,8 |
| maquinaria agricola peru | 1 | 30 | 3,3 % | 10,1 |
| kobelco sk210 | 0 | 27 | 0 % | 3,7 |
| kubota m108s | 1 | 18 | 5,6 % | 5,6 |

Hay visibilidad de maquinaria y pocas visitas en varias consultas. Conviene
trabajar primero las páginas existentes de Kubota, Kobelco, SK210 y BULL HD100.
El volumen de los modelos es pequeño: sirve para priorizar contenido, no para
prometer una cantidad de cotizaciones.

Las variantes «morgillo» y «morguillo» reúnen 171 de los 214 clics asociados a
consultas visibles. Sugiere una fuerte presencia de búsquedas de la propia
empresa dentro de esa muestra; no permite afirmar que ese porcentaje se aplique
a los 607 clics totales.

«kubota tarapoto» aporta una señal local real. No encontramos base suficiente
para producir muchas páginas por ciudad ni para afirmar volúmenes locales en
Pucallpa u otras sedes sin investigar más.

## Páginas: dónde enfocar el trabajo

| Página | Clics | Impresiones | CTR | Lectura |
| --- | ---: | ---: | ---: | --- |
| / | 411 | 2.134 | 19,3 % | Concentra 67,7 % de los clics totales; conservar lo que funciona. |
| /marcas/kubota/ | 31 | 930 | 3,3 % | Principal oportunidad comercial fuera de portada. |
| /maquinaria/ | 1 | 379 | 0,3 % | Revisar título y descripción comercial del catálogo. |
| /marcas/kobelco/ | 13 | 228 | 5,7 % | Consolidar marca y fichas vigentes. |
| /maquinaria/kobelco-sk210/ | 1 | 207 | 0,5 % | Ficha comercial con margen para mejorar clics. |
| /maquinaria/kubota-m135x/ | 7 | 151 | 4,6 % | Modelo que ya atrae visitas. |
| /maquinaria/kubota-m108s/ | 3 | 111 | 2,7 % | Revisar junto a su alias antiguo. |
| /eventos/agriexpo-peru-2026/ | 3 | 399 | 0,8 % | Hay exposición, pero no es la primera prioridad para cotizaciones de equipos. |

Las páginas de modelo y marca sugeridas son destinos apropiados por su contenido,
no una atribución demostrada de cada consulta: para eso se debe filtrar consulta
y página conjuntamente en Search Console.

## Recuperación de rutas antiguas

Las rutas /la-empresa/, /kobelco/, /contact-us/, /bull/, /front-page-2/,
/servicio/ e /implementosymaquinas/ recibieron en conjunto 62 clics en el periodo.
Están contempladas en el trabajo de redirecciones ya subido. Es una señal de que
la migración necesita consolidación; no significa que esos 62 clics hayan acabado
en error en el momento de la visita ni que sean recuperables en su totalidad.

También hay cuatro alias de producto con redirección en JavaScript y URL canónica:

| Alias | Destino actual | Clics | Impresiones |
| --- | --- | ---: | ---: |
| /maquinaria/demo-excavadora/ | /maquinaria/kobelco-sk210/ | 8 | 203 |
| /maquinaria/demo-tractor/ | /maquinaria/kubota-m108s/ | 4 | 350 |
| /maquinaria/demo-implemento/ | /maquinaria/maschio-b230/ | 2 | 52 |
| /maquinaria/demo-bull/ | /maquinaria/bull-hd100/ | 1 | 145 |

Siguiente mejora técnica propuesta: responder también con 301 desde Apache para
estos cuatro alias, conservando los enlaces y parámetros. Actualmente se conserva
el comportamiento existente; no se añadieron reglas durante esta auditoría.

El contenido antiguo de autos también aparece: /auto-loan-calculator/ recibió
217 impresiones y cero clics. No convertirlo en contenido comercial de maquinaria
ni redirigirlo a una página sin equivalencia. Ya está clasificado para mantener 404.

## Móvil y país

| Dispositivo | Clics | Impresiones | CTR | Posición media |
| --- | ---: | ---: | ---: | ---: |
| Ordenador | 359 | 2.835 | 12,7 % | 6,0 |
| Móviles | 247 | 4.901 | 5,0 % | 6,9 |
| Tablet | 1 | 21 | 4,8 % | 6,0 |

Móvil concentra 63,2 % de impresiones y 40,7 % de clics. Merece prioridad en la
revisión de velocidad y cotización. La diferencia de CTR no demuestra un problema
de velocidad: también influyen las consultas, posiciones y presentación de Google.

Perú aporta 523 clics y 6.417 impresiones. Las oportunidades anteriores corresponden
al informe global; antes de hacer cambios por ubicación conviene repetir el corte
solo para Perú. Se guardaron las diez primeras filas de países, no la tabla completa.

## Orden de ejecución recomendado

1. Proveedor publica `2d5451f`; anotar la fecha real. Comprobar las redirecciones
   cuando estén disponibles en el dominio, sin dar por publicada la copia de GitHub.
2. Verificar `generate_lead` con una solicitud de cotización de prueba coordinada
   y `whatsapp_click` con un clic. Mantener ambos resultados separados. Esta auditoría
   no envió formularios reales ni generó prospectos de prueba en Django.
3. Mejorar metadatos de /maquinaria/ y /marcas/; actualmente tienen títulos
   genéricos, heredan la descripción global y usan canónica sin barra final.
   Mantener la información administrable conectada al CMS y el diseño existente.
4. Añadir 301 HTTP para los cuatro alias demo que ya tienen equivalencia en código.
5. Revisar el flujo de cotización de las fichas prioritarias. El formulario `QuoteButton`
   está en las cards; la ficha de detalle tiene CTA de WhatsApp. Evaluar reutilizar
   ese mismo formulario en detalle, como tarea de esa página, sin rehacerla.
6. Diagnosticar los problemas móviles de Core Web Vitals antes de elegir soluciones.
   No se midió Lighthouse ni se modificaron fotos, vídeos o modelos 3D aquí.
7. Trabajar contenido útil de Kubota/Kobelco y las fichas prioritarias desde Django.
   Usar modelos, características y atención real; evitar páginas duplicadas por ciudad.
8. Revisar perfiles de Google Maps de las sedes elegibles, empezando por la
   información real de Tarapoto. Esta auditoría no consultó ni modificó perfiles Maps.

Comparar periodos de 28 días antes/después con la misma búsqueda y país, separando
tráfico de marca, equipos y contenido antiguo. Registrar cotizaciones confirmadas
y clics a WhatsApp por separado; no atribuir ventas a Search Console sin esa medición.

## Archivos y alcance

- `search-console-rendimiento-2026-12-14.json`: datos leídos de la interfaz y límites.
- `queries-2026-12-14.csv`: 420 consultas.
- `pages-2026-12-14.csv`: 122 páginas.
- `devices-2026-12-14.csv`: tres dispositivos.

Solo se añadieron documentos locales. No se cambió el sitio, diseño, catálogo,
imágenes, backend ni se publicó esta información de rendimiento en GitHub.
