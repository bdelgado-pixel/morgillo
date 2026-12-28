# Entrega de captación — 15 de diciembre de 2026

## Cambios terminados

- HD100 Pro creado en Django como producto 164, con siete especificaciones de la ficha de configuración 2026, PDF original e imagen extraída de esa ficha. El HD100 anterior (producto 3) se conserva como borrador para no mezclar versiones ni modificar sus relaciones históricas.
- Guía HD100 Pro actualizada y publicada en el CMS junto con M108S y SK210. Textos, imágenes y especificaciones siguen viniendo del CMS.
- Redirecciones HTTP 301 del producto, alias y guía anteriores hacia HD100 Pro. El sitemap utiliza las URLs nuevas.
- Confirmación `/cotizacion-enviada/`, protegida por recibo reciente tras aceptación del cotizador; noindex y fuera del sitemap. Sin duplicar generate_lead.
- Enlaces medibles y material comercial actualizados para HD100 Pro.

## Validación final

`node scripts/build-static.mjs --use-prepared` completado: 61 rutas y 54 alias de segmentos. 46 pruebas automatizadas aprobadas; typecheck sin errores; lint sin errores y tres advertencias preexistentes del editor. Auditoría de 57 HTML y 184 referencias: sin enlaces internos rotos ni problemas SEO detectados. Todos los archivos del manifiesto fueron verificados por SHA-256, incluidos el PDF y la imagen nuevos. Los otros 24 productos permanecen iguales.

Revisión de navegador de la ficha, imagen, datos, enlace PDF y apertura del cotizador para HD100 Pro; guía renderizada con enlace al producto. La ficha no mostró desborde horizontal en los anchos comprobados. Los informes anteriores de 624 revisiones responsive, 51 comprobaciones de confirmación, 23 de guías y 10 de navegación corresponden a la versión anterior a integrar Pro; se conservan como evidencia de regresión previa, no como una nueva ejecución completa.

## Publicación

Repositorio de entrega: `D:/Proyectos/morgillo-frontend`, rama `main`. Commit final `eeeb7eb`, subido correctamente a `origin/main`. La entrega se copia desde `out/`; únicamente se añaden los dos medios nuevos de Pro. Los medios existentes permanecen idénticos.

El proveedor debe desplegar la última versión de `main`, incluyendo `.htaccess`, archivos `_next/` y `cms-assets/`. Después se deben comprobar en el dominio las redirecciones y la cotización. La web estática no se actualiza solo por guardar contenido en Django.

Para Google Ads, la URL de confirmación será `https://morgillo.pe/cotizacion-enviada/` después del despliegue. Elegir una única conversión primaria por solicitud para evitar contar dos veces URL y generate_lead.
