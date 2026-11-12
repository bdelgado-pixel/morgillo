# Carrusel y métricas

## Administración
Se conserva el sistema anterior de campañas individuales. El carrusel de noticias fue retirado por solicitud del usuario. Las métricas de WhatsApp continúan activas.

En Métricas de la web se muestran páginas vistas, sesiones, clics de WhatsApp y sesiones con clic; filtros por fechas, área, origen y campaña. El listado permite distinguir vistas y clics de banners. Cada registro es una interacción, no un cliente ni una venta. Las sesiones de pestaña no equivalen a personas únicas. No se almacenan formularios, nombres, correos, teléfonos de visitantes ni parámetros de URL. Se respetan DNT/GPC. Los bloqueadores o fallos de conexión pueden impedir el registro.

## Publicación
1. Publicar el backend y ejecutar `python manage.py migrate` (migración 0008).
2. Configurar `DJANGO_PUBLIC_FRONTEND_ORIGINS=https://morgillo.pe,https://www.morgillo.pe` con los orígenes reales autorizados. Para pruebas locales añadir explícitamente el origen local.
3. Reiniciar Django y publicar la exportación frontend. `morgillo-config.json` debe apuntar al backend actualizado.
4. Dar permiso de lectura de InteractionEvent al personal que deba consultar métricas.
5. Crear/activar campañas vigentes. Si no hay campañas activas, el popup no aparece.

El endpoint público solo admite categorías y campos definidos, limita solicitudes y deduplica por identificador de evento. El panel requiere autenticación y permisos de Django. Los conteos son orientativos: un endpoint público no prueba que cada visita sea humana. No se ejecutaron migraciones contra producción ni se publicaron cambios.

Las métricas nuevas comienzan con la instalación; no pueden recuperar interacciones anteriores. Revisar periódicamente la retención de registros desde el administrador.
