# CSS y comprobación de publicación — 14/12/2026

## CSS conservado, fuera de la carga de producción

Se trasladaron 19.511 líneas de diseños históricos desde `app/globals.css` a
`app/styles/archive/legacy-design.css`. El archivo permanece como referencia;
no se importa en producción. Antes de moverlo se comprobó que las clases de esos
diseños no se usan en app, componentes, datos, librerías ni scripts públicos.
Los estilos compartidos actuales, tipografía, temas, accesibilidad y movimiento
reducido permanecen cargados. Los componentes actuales mantienen sus CSS modules.

No se hizo purga por cobertura de un único viewport. Las nuevas pruebas avisan
si se intenta reutilizar una clase archivada sin restaurar sus estilos.

- Fuente global: 356.886 a 17.638 bytes.
- Hoja principal compilada: aproximadamente 241 KB a 24 KB sin comprimir (~90 % menos).
- Diez páginas comparadas a 320, 390, 768 y 1440 px: 40 comparaciones sin diferencias
  en geometría, tipografía, colores, fondos y propiedades revisadas de sus elementos.
- Se probó apertura/cierre de cotización y modalidad Empresa en móvil.
- No se editaron archivos de medios, datos de productos ni backend.

## Lighthouse móvil local

Misma configuración de simulación móvil y vista previa estática en localhost.
El servidor local no reproduce compresión ni latencia del hosting.

| Ejecución | Rendimiento | LCP | Primer pintado de contenido |
| --- | ---: | ---: | ---: |
| Antes, poster ya priorizado | 82 | 3,770 s | 3,316 s |
| Después, primera ejecución concurrente | 72 | 10,017 s | 2,128 s |
| Después, repetición sin auditoría visual concurrente | 90 | 3,167 s | 2,111 s |
| Después, entrega final | 91 | 3,165 s | 2,154 s |

La primera medición posterior fue inconsistente durante pruebas concurrentes,
por lo que se repitió. Se conservan todos los resultados. La mediana de las tres
ejecuciones posteriores es 90 puntos y 3,167 s de LCP. No se afirma que el cambio
haya resuelto el grupo móvil de Search Console: requiere publicación y datos reales.

Referencias locales: `output/performance/mobile-local-after.json`,
`mobile-local-css-after.json`, `mobile-local-css-after-repeat.json`,
`mobile-local-css-final.json` y `output/playwright/css-visual-comparison.json`.

## Revisión del sitio ya publicado por el proveedor

Se comprobó el dominio público, sin entrar al hosting:

- 55 casos HTTP correctos: las 50 URLs revisadas en Search Console, cuatro alias
  demo de equipos y un caso adicional con query params.
- 24 URLs antiguas de ese informe responden 301 a sus equivalentes con destino 200.
- Cuatro PDF antiguos redirigen a archivos actuales con tipo application/pdf.
- Las 26 URLs sin equivalente siguen devolviendo 404.
- Los cuatro alias demo responden 301; se conservan los parámetros originales.
- Las 25 fichas y cinco marcas responden 200 con descripción, canónica correcta
  y BreadcrumbList; las fichas contienen «Solicitar cotización».
- La portada contiene Organization y el preload de prioridad alta del poster.
- El formulario publicado abre con Tractor Kubota M108S y M108S, también a 390 px.
- No se enviaron cotizaciones de prueba ni se verificó recepción real en Django/GA4.

Referencias: `output/performance/live-publication-check.json`,
`output/performance/live-catalog-check.json`.

## Incidencia adicional encontrada y corregida en la entrega local

La consola del navegador público mostró 404 al precargar archivos internos de
navegación de Next.js. En Windows, Next 16.3.5 exporta algunos segmentos en carpetas,
pero el navegador solicita nombres con puntos. Es un problema reportado en Next:
https://github.com/vercel/next.js/issues/85374

`scripts/static-segment-aliases.mjs`, integrado en la compilación, genera los nombres
equivalentes y conserva los archivos originales. Verifica que el contenido sea
idéntico y rechaza conflictos. La entrega tiene 51 alias internos adicionales.

Se probó en navegador la navegación de ficha a catálogo: cero respuestas 404 de
segmentos. La corrección funciona con archivos estáticos y no requiere cambios en
Apache, Django ni desactivar la precarga o la navegación de Next.js.

**Esta corrección y el CSS reducido requieren una nueva publicación del proveedor.**
Las comprobaciones del dominio corresponden a los commits anteriores ya publicados.

## Validación de desarrollo

43 pruebas aprobadas; TypeScript sin errores; lint sin errores (tres advertencias
anteriores del runtime del editor); compilación
`node scripts/build-static.mjs --use-prepared` completada. Se verificaron además los
51 pares de archivos de segmentos byte por byte y se conservaron todos los medios.
