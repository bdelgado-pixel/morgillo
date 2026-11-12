import json
from django.db import migrations

# Frozen copy of the user-confirmed locations; never imported by the public frontend.
INITIAL = json.loads(r'''[
  {
    "slug": "tarapoto",
    "name": "Tarapoto",
    "short_name": "",
    "region": "San Martín",
    "kind": "principal",
    "address": "Vía de Evitamiento Cdra. 28, Tarapoto",
    "hours": "Lunes a viernes: 7:00 a. m. – 7:00 p. m. · Sábados: 7:00 a. m. – 2:00 p. m.",
    "directions_video_url": "https://www.facebook.com/share/r/1SvZmnwNYb/?mibextid=wwXIfr",
    "longitude": "-76.37",
    "latitude": "-6.49",
    "position": 0
  },
  {
    "slug": "chiclayo",
    "name": "Chiclayo · Lambayeque",
    "short_name": "Chiclayo",
    "region": "Lambayeque",
    "kind": "sucursal",
    "address": "Sublote 02, sector Mocce, Lambayeque, Lambayeque, Perú",
    "hours": "",
    "directions_video_url": "",
    "longitude": "-79.8884",
    "latitude": "-6.73",
    "position": 1
  },
  {
    "slug": "trujillo",
    "name": "Trujillo",
    "short_name": "",
    "region": "La Libertad",
    "kind": "sucursal",
    "address": "Av. Ramón Castilla 1110, carretera a Huanchaco, Huanchaco, Trujillo, La Libertad, Perú",
    "hours": "",
    "directions_video_url": "",
    "longitude": "-79.05",
    "latitude": "-8.03",
    "position": 2
  },
  {
    "slug": "nueva-cajamarca",
    "name": "Nueva Cajamarca",
    "short_name": "",
    "region": "San Martín",
    "kind": "sucursal",
    "address": "Av. Cajamarca Sur 1141, Nueva Cajamarca, San Martín, Perú",
    "hours": "",
    "directions_video_url": "",
    "longitude": "-77.31",
    "latitude": "-5.94",
    "position": 3
  },
  {
    "slug": "pucallpa",
    "name": "Pucallpa",
    "short_name": "",
    "region": "Ucayali",
    "kind": "sucursal",
    "address": "Sector Santa Teresita, parcela El Arca de Noé, lote B2, Campo Verde, Ucayali, Perú",
    "hours": "",
    "directions_video_url": "",
    "longitude": "-74.55",
    "latitude": "-8.38",
    "position": 4
  },
  {
    "slug": "huancayo",
    "name": "Huancayo",
    "short_name": "",
    "region": "Junín",
    "kind": "sucursal",
    "address": "Carretera Central, km 13.5, Hualhuas, Junín, Perú",
    "hours": "",
    "directions_video_url": "",
    "longitude": "-75.21",
    "latitude": "-12.07",
    "position": 5
  },
  {
    "slug": "cusco",
    "name": "Cusco",
    "short_name": "",
    "region": "Cusco",
    "kind": "sucursal",
    "address": "Chingo Grande S/N, Saylla, Cusco, Perú",
    "hours": "",
    "directions_video_url": "",
    "longitude": "-71.98",
    "latitude": "-13.55",
    "position": 6
  },
  {
    "slug": "ica",
    "name": "Ica",
    "short_name": "",
    "region": "Ica",
    "kind": "sucursal",
    "address": "Panamericana Sur, km 296.20, Subtanjalla, Ica, Perú",
    "hours": "",
    "directions_video_url": "",
    "longitude": "-75.73",
    "latitude": "-14.07",
    "position": 7
  },
  {
    "slug": "callao",
    "name": "Callao",
    "short_name": "",
    "region": "Callao",
    "kind": "sucursal",
    "address": "Av. Guardia Chalaca 1802, Bellavista, Callao, Perú",
    "hours": "",
    "directions_video_url": "",
    "longitude": "-77.13",
    "latitude": "-12.06",
    "position": 8
  },
  {
    "slug": "lima",
    "name": "Lima",
    "short_name": "",
    "region": "Lima",
    "kind": "almacen",
    "address": "",
    "hours": "",
    "directions_video_url": "",
    "longitude": "-77.04",
    "latitude": "-12.04",
    "position": 9
  },
  {
    "slug": "bellavista",
    "name": "Bellavista",
    "short_name": "",
    "region": "San Martín",
    "kind": "construccion",
    "address": "",
    "hours": "",
    "directions_video_url": "",
    "longitude": "-76.59",
    "latitude": "-7.06",
    "position": 10
  }
]''')

def seed_branches(apps, alias):
    Branch = apps.get_model('content', 'Branch')
    site = apps.get_model('content', 'SiteSettings').objects.using(alias).first()
    # An empty installation/import destination must stay empty. seed_initial
    # calls this once when it creates SiteSettings for a brand-new website.
    if site is None:
        return
    for original in INITIAL:
        values = dict(original)
        slug = values.pop('slug')
        if slug == 'tarapoto' and site:
            values.update(address=site.address, hours=site.hours)
        Branch.objects.using(alias).get_or_create(slug=slug, defaults=values)
    content_type, _ = apps.get_model('contenttypes', 'ContentType').objects.using(alias).get_or_create(app_label='content', model='branch')
    Permission = apps.get_model('auth', 'Permission')
    group = apps.get_model('auth', 'Group').objects.using(alias).filter(name='Editores de contenido').first()
    if group:
        for action in ('view','add','change','delete'):
            permission, _ = Permission.objects.using(alias).get_or_create(content_type=content_type, codename=f'{action}_branch', defaults={'name':f'Can {action} branch'})
            group.permissions.add(permission)

def forward(apps, schema_editor):
    seed_branches(apps, schema_editor.connection.alias)

class Migration(migrations.Migration):
    dependencies = [('content','0006_branch'), ('auth','0012_alter_user_first_name_max_length')]
    operations = [migrations.RunPython(forward, migrations.RunPython.noop)]
