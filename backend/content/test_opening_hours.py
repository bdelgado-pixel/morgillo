from importlib import import_module
from types import SimpleNamespace
from django.apps import apps
from django.test import TestCase
from content.models import SiteSettings

migration = import_module("content.migrations.0005_official_opening_hours")

class OpeningHoursTests(TestCase):
    def test_schedule_remains_in_cms_and_is_reversible(self):
        site = SiteSettings.objects.create(pk=1, name="Morgillo", hours=migration.OLD)
        editor = SimpleNamespace(connection=SimpleNamespace(alias="default"))
        migration.forward(apps, editor)
        site.refresh_from_db()
        self.assertEqual(site.hours, migration.NEW)
        migration.backward(apps, editor)
        site.refresh_from_db()
        self.assertEqual(site.hours, migration.OLD)

    def test_rollback_does_not_overwrite_subsequent_admin_edits(self):
        site = SiteSettings.objects.create(pk=1, name="Morgillo", hours="Horario editado en el CMS")
        migration.backward(apps, SimpleNamespace(connection=SimpleNamespace(alias="default")))
        site.refresh_from_db()
        self.assertEqual(site.hours, "Horario editado en el CMS")
