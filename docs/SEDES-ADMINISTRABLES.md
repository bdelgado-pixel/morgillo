# Sedes administrables · Morgillo

Implementación local del 28/10/2026. Pendiente de revisión y publicación en Git.

## Uso desde Django

1. Entrar en **Empresa → Sedes**.
2. **Añadir sede** para crear una ubicación; pulsar su nombre para editarla.
3. Completar nombre, región y tipo: sede principal, sucursal, almacenes o en construcción.
4. Escribir una dirección únicamente si está confirmada. Sin dirección no se ofrece «Cómo llegar».
5. Opcionalmente añadir nombre corto, información de atención, horario, WhatsApp propio y video de cómo llegar.
6. Las coordenadas son opcionales. Sin ellas la sede aparece en la lista y en el footer; cuando se añaden ambos valores también aparece su pin. En Google Maps, clic derecho sobre la ubicación: el primer valor es la latitud y el segundo la longitud.
7. **Visible en Contacto y en el footer** permite ocultarla sin borrarla. Eliminar usa la confirmación habitual de Django.
8. **Orden** permite decidir la posición en la lista y en el footer. Solo puede haber una sede principal visible.

La ficha y la tarjeta de la oficina principal en Contacto, y la dirección principal del footer, toman los datos de esa sede. El horario general del sitio sigue en Configuración; cada sede puede indicar su propio horario en su ficha.

## Una sola lista para toda la web

- `Branch` es la fuente de las sedes; no queda un catálogo de ciudades fijo en el frontend.
- `/api/content/` incluye `locations` para la copia pública inicial.
- `/api/locations/` entrega solo ubicaciones visibles, ordenadas y sin campos internos. Solo permite lectura pública.
- Un proveedor compartido actualiza Contacto y el footer con la misma respuesta: al abrir la página y, como máximo, cada 10 minutos al volver a una pestaña visible.
- Las altas, cambios, ocultaciones y eliminaciones no requieren compilar de nuevo el frontend cuando está conectado al backend.
- Una lista vacía válida elimina las sedes de la presentación: no vuelve a cargar las antiguas.
- Si Django está temporalmente inaccesible, se conserva la última copia disponible para mantener la página usable.
- La agrupación de pines usa distancia entre coordenadas, incluidas nuevas sedes, y no depende de una lista de ciudades.

## Publicación, después de la aprobación del usuario

1. Actualizar primero el backend y ejecutar `python manage.py migrate`.
2. Las migraciones 0006 y 0007 crean Sedes y trasladan las once ubicaciones ya confirmadas. En una instalación existente se preservan la dirección y el horario de la sede principal del CMS. No se reinsertan en cada visita.
3. En instalaciones nuevas, `seed_initial` crea esas sedes al crear por primera vez la configuración del sitio; repetirlo conserva las ediciones y eliminaciones.
4. El grupo existente «Editores de contenido» recibe los permisos de sedes. Para otros roles se asignan desde Grupos/Usuarios.
5. Generar el frontend con la versión actualizada del backend y publicar `out/`.
6. Confirmar `backendUrl` HTTPS en `morgillo-config.json`. Usa el mismo origen público de Django configurado para las campañas.
7. Incluir los orígenes reales del frontend en `DJANGO_PUBLIC_FRONTEND_ORIGINS`. El permiso CORS de sedes es exclusivamente para GET/HEAD; no habilita escritura, administración ni credenciales.

No se requieren una instancia Node.js, una clave de mapas ni tokens públicos. El panel mantiene autenticación, permisos y CSRF de Django.

## Validación local

- Base SQLite aislada de revisión, fuera del proyecto y sin modificar la base remota ni sus credenciales.
- 67 pruebas Django correctas, incluidas altas/ediciones/ocultaciones/eliminaciones desde el admin, permisos, validación, respuestas vacías y compatibilidad con exportación de datos.
- 25 pruebas frontend correctas: datos inválidos, lista vacía, nuevas coordenadas, agrupación y URLs seguras.
- Compilación estática comprobada. Se preservan las imágenes preparadas y los tres modelos 3D.
- El servidor local de revisión proporciona una configuración de conexión local al navegador sin escribir esa dirección en la configuración de producción.

## Archivos principales

- Backend: content/models.py, admin.py, admin_site.py, serializers.py, views.py, middleware.py, config/urls.py, migraciones 0006/0007 y seed_initial.
- Frontend: LocationsProvider, ContactLocations, LocationsMap, Footer, app/layout.tsx, types/content.ts, lib/content, lib/locations y lib/locations-map.
- Compatibilidad estática: app/api/locations/route.ts, scripts/static-assets.mjs y STATIC-HOSTING.md.

Comprobación en navegador: alta, edición y ocultación reflejadas en ambas vistas sin recargar ni recompilar; eliminación del registro de prueba y lista completamente vacía comprobadas; once sedes originales restauradas. Vista final sin errores de consola. Contacto y footer sin desbordamiento horizontal en 320, 768 y 1440 px. La configuración de producción de morgillo-config.json se conserva; se retiró el archivo HTML temporal de revisión.
