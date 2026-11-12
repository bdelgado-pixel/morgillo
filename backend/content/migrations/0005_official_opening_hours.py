from django.db import migrations

OLD = "Lunes a sábado · 8:00 – 19:00"
NEW = "Lunes a viernes: 7:00 a. m. – 7:00 p. m. · Sábados: 7:00 a. m. – 2:00 p. m."

def forward(apps, schema_editor):
    apps.get_model("content", "SiteSettings").objects.using(schema_editor.connection.alias).filter(pk=1).update(hours=NEW)

def backward(apps, schema_editor):
    apps.get_model("content", "SiteSettings").objects.using(schema_editor.connection.alias).filter(pk=1, hours=NEW).update(hours=OLD)

class Migration(migrations.Migration):
    dependencies = [("content", "0004_clienteinteresado")]
    operations = [migrations.RunPython(forward, backward)]
