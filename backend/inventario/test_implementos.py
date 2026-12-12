from django.core.exceptions import ValidationError
from django.test import TestCase
from content.models import Branch, Category, MediaAsset, Product
from .implementos_models import StockImplemento, MovimientoImplemento


class ImplementosTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        foto = MediaAsset.objects.create(title='Foto de prueba', alt='test', file='library/prueba.png')
        cat = Category.objects.create(slug='implementos', name='Implementos', description='', image=foto)
        sede = Branch.objects.create(slug='almacen-pruebas', name='Almacen de pruebas', region='San Martin')
        producto = Product.objects.create(name='Arado de prueba', slug='arado-prueba', model='A100',
                                          category=cat, description='Implemento para pruebas')
        cls.stock = StockImplemento.objects.create(producto=producto, sede=sede, stock_minimo=2)

    def test_entradas_salidas_y_alerta(self):
        self.stock.refresh_from_db()
        self.assertEqual(self.stock.cantidad, 0)
        self.assertTrue(self.stock.stock_bajo)
        MovimientoImplemento.objects.create(usuario=get_user_model().objects.get_or_create(username='auditoria_usuario_test')[0], stock=self.stock, tipo='entrada', cantidad=8)
        self.stock.refresh_from_db()
        self.assertEqual(self.stock.cantidad, 8)
        self.assertFalse(self.stock.stock_bajo)
        MovimientoImplemento.objects.create(usuario=get_user_model().objects.get_or_create(username='auditoria_usuario_test')[0], stock=self.stock, tipo='salida', cantidad=7)
        self.stock.refresh_from_db()
        self.assertEqual(self.stock.cantidad, 1)
        self.assertTrue(self.stock.stock_bajo)

    def test_no_permite_stock_negativo(self):
        with self.assertRaises(ValidationError):
            MovimientoImplemento.objects.create(usuario=get_user_model().objects.get_or_create(username='auditoria_usuario_test')[0], stock=self.stock, tipo='salida', cantidad=99)
        self.stock.refresh_from_db()
        self.assertEqual(self.stock.cantidad, 0)
        self.assertEqual(MovimientoImplemento.objects.count(), 0)

    def test_historial_no_se_reescribe(self):
        mov = MovimientoImplemento.objects.create(usuario=get_user_model().objects.get_or_create(username='auditoria_usuario_test')[0], stock=self.stock, tipo='entrada', cantidad=2)
        with self.assertRaises(ValidationError):
            mov.save()


    def test_auditoria_automatica(self):
        from inventario.auditoria import AuditoriaEvento
        from inventario.implementos_models import (
            MovimientoImplemento, StockImplemento
        )

        usuario = get_user_model().objects.get_or_create(
            username="auditoria_usuario_test"
        )[0]

        anterior = StockImplemento.objects.get(
            pk=self.stock.pk
        ).cantidad

        movimiento = MovimientoImplemento.objects.create(
            stock=self.stock,
            usuario=usuario,
            tipo="entrada",
            cantidad=2,
            detalle="Prueba de ingreso",
        )

        evento = AuditoriaEvento.objects.filter(
            accion="STOCK",
            entidad="StockImplemento",
            objeto_id=str(self.stock.pk),
        ).order_by("-id").first()

        self.assertIsNotNone(evento)
        self.assertEqual(evento.actor_id, usuario.pk)
        self.assertEqual(
            evento.valor_anterior["cantidad"], anterior
        )
        self.assertEqual(
            evento.valor_nuevo["cantidad"], anterior + 2
        )
        self.assertEqual(
            evento.valor_nuevo["movimiento_id"], movimiento.pk
        )

    def test_movimiento_sin_usuario_revertido(self):
        from inventario.auditoria import AuditoriaEvento
        from inventario.implementos_models import (
            MovimientoImplemento, StockImplemento
        )

        anterior = StockImplemento.objects.get(
            pk=self.stock.pk
        ).cantidad
        eventos = AuditoriaEvento.objects.count()

        with self.assertRaises(ValueError):
            MovimientoImplemento.objects.create(
                stock=self.stock,
                tipo="entrada",
                cantidad=1,
            )

        self.assertEqual(
            StockImplemento.objects.get(
                pk=self.stock.pk
            ).cantidad,
            anterior,
        )
        self.assertEqual(
            AuditoriaEvento.objects.count(), eventos
        )


from django.contrib.auth import get_user_model
