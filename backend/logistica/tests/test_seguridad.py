from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient


class PruebaSeguridadLogistica(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_anonimo_no_consulta_traslados(self):
        response = self.client.get("/api/app/traslados/")
        self.assertEqual(response.status_code, 401)

    def test_usuario_sin_rol_no_consulta_traslados(self):
        user = get_user_model().objects.create_user("sin_rol", password="SoloDemo77!")
        self.client.force_authenticate(user=user)
        response = self.client.get("/api/app/traslados/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["total"], 0)

    def test_usuario_sin_rol_no_crea_traslado(self):
        user = get_user_model().objects.create_user("sin_rol2", password="SoloDemo77!")
        self.client.force_authenticate(user=user)
        response = self.client.post("/api/app/traslados/", {"sede_origen_id": 1}, format="json")
        self.assertEqual(response.status_code, 403)
