# Diagnóstico móvil: LCP

## Datos reales de Search Console

Revisado el 14/12/2026. Informe actualizado el 12/12/2026:

- 31 URLs necesitan mejorar, agrupadas con la portada como ejemplo.
- Problema: LCP superior a 2,5 segundos en móvil.
- LCP del grupo: 2,7 segundos; primera detección 03/12/2026.
- No se inició «Validar corrección»: aún depende de la publicación del proveedor
  y de nuevas mediciones de usuarios reales.

Fuente: https://search.google.com/search-console/core-web-vitals/drilldown?resource_id=https%3A%2F%2Fmorgillo.pe%2F&item_key=CAMQAhgC

## Auditoría y corrección aplicada

Lighthouse móvil identificó como elemento LCP el vídeo principal de la portada,
con `/videos/kubota-poster.webp` como imagen inicial. La imagen ya era descubrible
en HTML, pero se descargaba con prioridad Medium y faltaba fetchpriority=high.

`components/home/VideoHero.tsx` ahora usa `preload` de React DOM para precargar
la imagen visible con prioridad alta. Si el CMS cambia su poster, se usa esa URL;
no se sustituye el contenido administrable ni se cargan las tres portadas a la vez.

El HTML exportado incluye el preload en el head y Lighthouse confirma prioridad
High y la recomendación de prioridad cumplida. Se mantienen archivos de imagen,
vídeos, dimensiones, diseño y reproducción existentes.

Referencia técnica: https://web.dev/learn/performance/video-performance

## Resultados y límites

| Medición móvil | LCP | Rendimiento | Prioridad del poster |
| --- | ---: | ---: | --- |
| Dominio público, antes | 3,41 s | 82/100 | Medium |
| Compilación local, antes | 3,770 s | 81/100 | Medium |
| Compilación local, después | 3,770 s | 82/100 | High |

Son ejecuciones individuales de Lighthouse con simulación móvil. La puntuación
varía con el entorno; no se atribuye el cambio de un punto al ajuste. No hubo una
mejora observable del LCP total local. La comparación con el dominio no constituye
un antes/después, porque son entornos diferentes. El servidor de vista previa local
no representa la compresión ni latencia del hosting. Las llamadas al CMS desde
localhost pueden fallar por CORS o porque Django de pruebas no está ejecutándose.

Se verificó aparte por HEAD que el hosting Apache ya responde con gzip para HTML
y CSS al solicitar compresión. Por eso no se modificó .htaccess para compresión.

## Siguiente bloqueo que debe investigarse

Lighthouse encontró hojas CSS que bloquean el primer pintado. En la ejecución
local posterior, la hoja principal tiene aproximadamente 241 KB sin comprimir,
y la cobertura inicial marca gran parte sin usar en el primer viewport.

Esto no significa que pueda eliminarse ese CSS: contiene estilos de otras páginas,
responsive, componentes interactivos y estados que la prueba inicial no ejercita.
La siguiente tarea debe estudiar cómo separar CSS de páginas/componentes para que
la portada cargue menos estilos críticos, validando el aspecto y las interacciones.
No se eliminaron estilos ni se hizo una purga automática en esta tarea.

## Validación

- 39 pruebas existentes aprobadas.
- TypeScript sin errores.
- Lint sin errores; tres advertencias anteriores en el runtime del editor.
- `node scripts/build-static.mjs --use-prepared` completado.
- Preload con URL y prioridad correctas comprobado en `out/index.html`.
- Lighthouse posterior confirma que el navegador usa prioridad High.
- Sin cambios en backend ni archivos de medios.

Los JSON de las mediciones se conservaron localmente en `output/performance/`:
`search-console-mobile.json`, `mobile-live-before.json`, `mobile-local-before.json`
y `mobile-local-after.json`. No se publican con el frontend.
