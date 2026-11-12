# Mapa de sedes de Morgillo

Implementación local, con rediseño de pines aprobado por el usuario el 28/10/2026. Pendiente de su revisión antes de publicar en GitHub.

## Datos confirmados por gerencia a través del usuario

- Chiclayo / Lambayeque: sublote 02, sector Mocce, Lambayeque. Se unifica con la ubicación que ya figuraba como Lambayeque para evitar duplicados.
- Trujillo: Av. Ramón Castilla 1110, carretera a Huanchaco, Huanchaco, Trujillo, La Libertad.
- Nueva Cajamarca: Av. Cajamarca Sur 1141, Nueva Cajamarca, San Martín.
- Lima: solo almacenes; sin dirección confirmada, por eso no se muestra «Cómo llegar».
- Bellavista, San Martín: en construcción; sin dirección ni indicación de visita presencial.

## Diseño y funcionamiento

- Mapa con océano azul suave, países vecinos y límites departamentales discretos. Pines rojos, estrella para la sede principal, almacenes grises y obra en ámbar.
- Solo aparece la etiqueta de la ubicación seleccionada; se eliminan las cajas permanentes y líneas de conexión entre nombres y puntos.
- El grupo del norte reúne tres ubicaciones al alejarse; al pulsarlo se amplía y muestra Tarapoto, Nueva Cajamarca y Bellavista por separado.
- Lima y Callao se conservan en un grupo con dos opciones porque sus puntos siguen coincidiendo incluso al ampliar. Cada opción tiene su propia ficha.
- Controles de acercar, alejar y volver a todo el Perú. Lista de sedes equivalente con botones accesibles por teclado.
- Seleccionar actualiza dirección, estado, Google Maps y contacto por WhatsApp. En celular lleva a la ficha; respeta la preferencia de movimiento reducido.
- La dirección y horarios de Tarapoto se administran en Empresa → Sedes. El horario general sigue en Configuración. Lima y Bellavista no llevan a direcciones inventadas.
- Se mantienen los enlaces del footer con ?sede=lima o ?sede=bellavista.
- No se requiere librería de mapas, clave API ni descarga de mapas al entrar. Google Maps se abre al pulsar «Cómo llegar».
- Los puntos son referencias por ciudad, no coordenadas verificadas de la puerta. La navegación usa las direcciones confirmadas.

## Fuente cartográfica

Natural Earth, datos de dominio público. Se extraen Perú, Ecuador, Colombia, Brasil, Bolivia y Chile de admin-0 1:50m; los departamentos peruanos proceden de admin-1 1:10m. Los trazados se simplifican y se incluyen localmente, sin solicitudes externas en el navegador.

- https://github.com/nvkelso/natural-earth-vector/blob/master/geojson/ne_50m_admin_0_countries.geojson
- https://github.com/nvkelso/natural-earth-vector/blob/master/geojson/ne_10m_admin_1_states_provinces.geojson
- https://www.naturalearthdata.com/about/terms-of-use/

## Archivos

- backend/content/models.py (Branch): direcciones, estados, horarios y coordenadas administrables. data/locations.ts conserva los tipos de ubicación y el enlace seguro a Maps.
- data/peru-map.ts: trazados geográficos locales.
- lib/locations-map.ts: proyección, cámara y agrupación de ubicaciones.
- components/contact/LocationsMap.tsx y LocationsMap.module.css: mapa, lista y ficha responsive con tema claro y oscuro.
- app/contacto/page.tsx: integración del mapa.
- components/layout/Footer.tsx: sedes y enlaces a sus fichas.
- tests/locations.test.mjs y tests/locations-map.test.mjs: integridad de direcciones, grupos, coordenadas y límites de zoom.

## Validación

- 22 pruebas frontend correctas, TypeScript sin errores.
- Lint sin errores; conserva las dos advertencias previas de Eventos.
- Compilación y comprobación visual local registradas en la entrega del 28/10/2026.
- Revisión final: 46 páginas y 170 recursos/enlaces locales correctos; 84 archivos públicos del CMS y los tres modelos 3D sin cambios de contenido.
- Anchos de 320, 390, 768, 1024 y 1920 px comprobados sin desbordamiento horizontal del mapa.
- Selección con clic y Enter, expansión del norte, opciones separadas de Lima/Callao, zoom y vuelta al Perú comprobados en navegador.
- Menú del grupo Lima/Callao completo dentro del mapa a 320 px; fichas de almacenes y obra sin enlace a una dirección inexistente.
- Enlace directo ?sede=lima verificado; sin errores de consola en la página real. Tema claro restaurado al terminar.
- Se retiró la página temporal de revisión del directorio out/.

Ajuste de modo claro (28/10/2026): Perú en tono arena suave, países vecinos en gris acero y océano azul con mayor contraste. Contorno y divisiones departamentales reforzados, etiquetas más legibles. Modo oscuro conserva sus colores y trazos previos. Cambio de presentación limitado a LocationsMap.module.css; build, TypeScript y lint sin errores (dos advertencias previas de Eventos).

Sedes administrables (28/10/2026): el mapa y el footer usan la lista publicada por Django, con actualización automática y agrupación de nuevas ubicaciones. Ver docs/SEDES-ADMINISTRABLES.md.
