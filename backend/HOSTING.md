# Morgillo Django: entrega al proveedor

Este repositorio contiene el backend en su raíz, separado del frontend. Subirlo a Git conserva el código, pero **no traslada automáticamente la base de datos, sus usuarios ni los archivos guardados en ella**.

## Configuración privada del hosting

Usar Python 3.12, versión con la que se ha probado el proyecto, e instalar `requirements.txt`. Conservar la base PostgreSQL actual si se desea mantener el contenido y el administrador existentes. El proveedor debe introducir por un canal privado:

- `DJANGO_SECRET_KEY`: clave privada de Django.
- `DATABASE_URL`: conexión PostgreSQL; no subirla a Git.
- `DJANGO_ALLOWED_HOSTS`: dominio real del backend, sin protocolo.
- `DJANGO_CSRF_TRUSTED_ORIGINS`: origen HTTPS real del backend desde el que se abrirá el administrador.
- `DJANGO_DEBUG=false`, `DJANGO_SECURE_SSL_REDIRECT=true`.
- `MEDIA_STORAGE=database` si se sigue usando la biblioteca actual guardada en PostgreSQL.
- `DJANGO_PUBLIC_FRONTEND_ORIGINS=https://morgillo.pe,https://www.morgillo.pe` para permitir las consultas públicas del frontend.

La plantilla `.env.production.example` no contiene credenciales. En una actualización, conservar el `.env` o las variables existentes del servidor; no sustituirlos por la plantilla ni por una configuración local de pruebas. Solo en una instalación nueva se completa la plantilla. Si hay un proxy TLS de confianza, el proveedor puede activar `DJANGO_TRUST_PROXY=true` después de comprobar que el proxy sustituye `X-Forwarded-Proto`.

```text
pip install -r requirements.txt
python manage.py migrate --noinput
python manage.py collectstatic --noinput
python manage.py check
```

No ejecutar cargas de demostración ni importaciones sobre una base que ya tiene contenido. Si se traslada la base a otro servidor, generar un respaldo privado y seguir los comandos de exportación e importación existentes; no enviar respaldos, usuarios o contraseñas al repositorio Git. Si el hosting usa archivos en disco, necesita almacenamiento persistente y una migración de medios; `MEDIA_STORAGE=filesystem` por sí solo no copia las imágenes que están en PostgreSQL.

## Entrada de la aplicación

- cPanel/Passenger: raíz de aplicación = raíz del repositorio; archivo de inicio `passenger_wsgi.py`; objeto `application`.
- Gunicorn: `gunicorn config.wsgi:application --bind 127.0.0.1:8000` detrás del servidor HTTPS del proveedor.
- Exponer `/admin/`, `/api/content/`, `/api/campaigns/`, `/api/locations/`, `/api/media/` y `/api/health/` desde el backend. El frontend estático debe publicarse como otra raíz o dominio.
- Los archivos administrativos de `/static/` se generan con `collectstatic` y los sirve WhiteNoise. No usar el servidor de desarrollo `runserver` en producción.

## Qué se conserva

Esta actualización añade la administración de Sedes: las migraciones 0006/0007 crean su tabla y cargan las once ubicaciones confirmadas, conservando catálogo, usuarios e imágenes existentes. La migración 0005 actualiza el horario general aprobado. Se deben ejecutar las migraciones sobre la base real del hosting, sin reemplazarla por una base vacía. Se conserva la autenticación del administrador. CORS se limita a lecturas de `/api/content/`, `/api/campaigns/` y `/api/locations/` desde los orígenes configurados; no habilita administración, interesados ni credenciales del navegador. Ver `docs/SEDES-ADMINISTRABLES.md`.

## Comprobación del proveedor

1. Abrir `https://DOMINIO-REAL-DEL-BACKEND/api/health/`: debe responder `{"status":"ok"}`.
2. Confirmar que el administrador conserva los productos y archivos de la base actual.
3. Abrir `/api/content/` y comprobar catálogo y marcas.
4. Comprobar `/api/locations/` y la sección Empresa → Sedes del administrador. Conservar `backendUrl` HTTPS en `morgillo-config.json` del frontend para las campañas y sedes en vivo.
5. Revisar frontend, imágenes, PDFs, filtros, modelos 3D y WhatsApp desde el dominio final.

El comando antiguo `seed_initial` usa imágenes del frontend original. No es necesario para una base existente y no se debe usar como sustituto de trasladar los datos reales.
