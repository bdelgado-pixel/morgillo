# Morgillo: publicación sin servidor Node.js

## Repositorio de frontend

- Rama `main`: contiene los archivos generados de `out`, listos para servir desde la raíz de la web.
- Rama `source`: contiene el código Next.js y las herramientas para generar una nueva entrega.
- El proveedor debe desplegar `main` como **sitio estático**. No ejecutar `npm start`, Next.js, PM2 ni un proceso Node.js en producción.
- La carpeta publicada debe incluir `_next`, `models`, `cms-assets`, las páginas y los archivos que empiezan por punto (`.htaccess` y `.nojekyll`).
- Publicar en la raíz del dominio; este proyecto no está preparado para un subdirectorio tipo `/morgillo`.

## Generar una entrega nueva

En la rama `source`, instalar Node.js compatible con Next.js 16 (20.9 o superior), ejecutar `npm ci`, copiar `.env.example` a `.env.local` y completar:

```dotenv
CONTENT_SOURCE=cms
CMS_INTERNAL_URL=http://127.0.0.1:8000
SITE_URL=https://morgillo.pe
CMS_PUBLIC_URL=
```

`CMS_INTERNAL_URL` es la dirección accesible desde el equipo que compila. Puede ser el Django local o la dirección HTTPS del backend publicado, sin `/api/` al final. `SITE_URL` es el dominio público del frontend. No usar contraseñas en estas direcciones.

```text
npm run build
npm run preview
```

`build` lee el contenido público de Django, copia las imágenes y PDFs referenciados, y genera `out/`. Falla si no puede obtener el catálogo o alguno de sus archivos; no publica silenciosamente un catálogo vacío ni datos de demostración. `preview` sirve localmente esa carpeta para revisarla; es una herramienta de prueba, no un requisito del hosting.

Los productos, páginas de marca, servicios, eventos, noticias, teléfono, misión y demás contenido son una copia del CMS al momento de generar la entrega. **Después de modificar ese contenido en Django hay que regenerar y publicar `out`**, especialmente al crear o quitar páginas. Esto también actualiza las etiquetas de estado de eventos calculadas al compilar.

No crear ni editar productos en el código para sustituir al CMS.

## Campañas y sedes conectadas a Django

Cuando el proveedor tenga el backend en HTTPS, puede completar el archivo público `morgillo-config.json` de la rama `main`:

```json
{"backendUrl":"https://DOMINIO-REAL-DEL-BACKEND"}
```

Es un origen público, sin rutas, credenciales ni tokens. Alternativamente, definir `CMS_PUBLIC_URL` antes de generar la entrega. Django debe permitir `https://morgillo.pe` y, si se usa, `https://www.morgillo.pe` en `DJANGO_PUBLIC_FRONTEND_ORIGINS`.

Con esta configuración las campañas se leen una vez al abrir la página. El aviso y la franja de inicio comparten esa respuesta y se vuelve a consultar como máximo cada 5 minutos, solo mientras la pestaña está visible. Las imágenes nuevas se leen desde Django. El catálogo continúa siendo estático. Sin esa dirección, la web funciona con la copia exportada de campañas; su vencimiento usa el reloj actual del visitante, no el día de compilación. Las campañas programadas que aún no eran públicas al exportar requieren conexión a Django o una nueva entrega.

Los formularios siguen abriendo WhatsApp con el mensaje preparado y el área correcta. No usan tokens ni guardan consultas mediante el antiguo proxy Node.js.

Las sedes del mapa, Contacto y footer leen `/api/locations/` una vez al abrir la página, con la misma configuración. Se vuelven a consultar como máximo cada 10 minutos y solo al regresar a la pestaña cuando ya pasó ese tiempo. `morgillo-config.json` se descarga una sola vez y se reutiliza. Añadir, editar, ocultar o eliminar una sede en Django no requiere regenerar el frontend. Primero se deben aplicar las migraciones 0006 y 0007 del backend. Una respuesta vacía retira todas las sedes; si el backend no responde, se conserva la última copia disponible. La administración y el orden de publicación se explican en `docs/SEDES-ADMINISTRABLES.md`.

El sitio que está en `main` se generó a mano desde `out/` y después recibió cambios que no están en esta rama (vídeo de portada, Analytics, `morgillo-social.css`, `morgillo-footer.css` y `morgillo-arrows.js`). No hay un workflow de GitHub: publicar sigue siendo copiar `out/` sobre `main`. Sustituir por completo el `main` actual con un `out/` de esta rama quitaría esas piezas. Mientras tanto, `main` carga `morgillo-live-refresh.js` antes del resto de scripts. Ese archivo agrupa las consultas que ya hace el JavaScript publicado y aplica los mismos intervalos. La compilación también lo inserta al inicio de cada HTML.

## Apache y Nginx

En Apache se incluye `.htaccess` con tipos MIME y página 404. Las rutas con barra final corresponden a directorios con `index.html`. En Nginx usar la carpeta de publicación como `root` y:

```nginx
location / { try_files $uri $uri/ =404; }
error_page 404 /404.html;
```

No redirigir todas las rutas inexistentes a la portada. No eliminar los `.txt` que genera Next.js: los utiliza para navegar entre páginas.

## Cambios de compatibilidad

- Se conservan el diseño, los tres modelos 3D optimizados, filtros del catálogo, WhatsApp y URLs compartibles con parámetros.
- Las antiguas rutas de categorías abren el catálogo filtrado mediante una redirección en el navegador.
- Las fotos y PDFs publicados están en `cms-assets`; no dependen del proxy de medios de Next.js ni de `/_next/image`.
- Las rutas Node.js antiguas no utilizadas por los formularios se conservan como referencia en `server-only/`, fuera del sitio publicado. El endpoint privado de Django conserva su protección.
- SEO, sitemap y robots se generan con `SITE_URL`, nunca con el `localhost` que pueda estar guardado en el CMS.

Documentación oficial: https://nextjs.org/docs/app/guides/static-exports
