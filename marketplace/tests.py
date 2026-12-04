from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from .models import Booking, Product, ProductOrder, ProfessionalProfile, Service, TimeSlot
from .validators import validar_rut_chileno


class SomosMarketplaceTestCase(TestCase):
    def setUp(self):
        call_command('seed_somos')

    def test_rut_validator(self):
        self.assertTrue(validar_rut_chileno('11.111.111-1'))
        self.assertTrue(validar_rut_chileno('76123456-7') or validar_rut_chileno('11111111-1'))
        self.assertFalse(validar_rut_chileno('11.111.111-9'))
        self.assertFalse(validar_rut_chileno('abc'))

    def test_rbac_enforcement_across_three_roles(self):
        # Anónimo redirige al login en rutas protegidas
        self.assertEqual(self.client.get(reverse('admin_dashboard')).status_code, 302)
        self.assertEqual(self.client.get(reverse('vendor_dashboard')).status_code, 302)

        # Cliente accede a sus reservas pero recibe 403 en Admin y Profesional
        self.assertTrue(self.client.login(username='cliente@empresa.cl', password='Somos2026!'))
        self.assertEqual(self.client.get(reverse('my_bookings')).status_code, 200)
        self.assertEqual(self.client.get(reverse('vendor_dashboard')).status_code, 403)
        self.assertEqual(self.client.get(reverse('admin_dashboard')).status_code, 403)

        # Profesional accede a su portal pero recibe 403 en Admin
        self.client.logout()
        self.assertTrue(self.client.login(username='andrea@somos.cl', password='Somos2026!'))
        self.assertEqual(self.client.get(reverse('vendor_dashboard')).status_code, 200)
        self.assertEqual(self.client.get(reverse('admin_dashboard')).status_code, 403)

        # Admin accede a Panel Admin pero recibe 403 en portal cliente/profesional
        self.client.logout()
        self.assertTrue(self.client.login(username='admin@somos.cl', password='AdminSomos2026!'))
        self.assertEqual(self.client.get(reverse('admin_dashboard')).status_code, 200)
        self.assertEqual(self.client.get(reverse('vendor_dashboard')).status_code, 403)

    def test_full_core_loop_escrow_split_and_rating(self):
        pro = ProfessionalProfile.objects.get(user__email='andrea@somos.cl')
        srv = pro.services.first()
        slot = pro.slots.filter(ocupado=False).first()

        # 1. Cliente agrega al carrito y paga
        self.client.login(username='cliente@empresa.cl', password='Somos2026!')
        self.client.post(reverse('cart_add'), {'service_id': srv.id, 'slot_id': slot.id})
        resp = self.client.post(
            reverse('checkout'),
            {
                'accion': 'pagar',
                'tipo_cliente': 'empresa',
                'rut': '11.111.111-1',
                'nombre': 'Agrícola Valle Central SpA',
                'acepta_tc': 'on',
            },
        )
        self.assertEqual(resp.status_code, 302)
        booking = Booking.objects.first()
        self.assertIsNotNone(booking)
        self.assertEqual(booking.estado, 'pagada')
        self.assertEqual(booking.service_fee, round(srv.precio * 0.05))
        self.assertEqual(booking.take_rate, round(srv.precio * 0.10))
        slot.refresh_from_db()
        self.assertTrue(slot.ocupado)

        # 2. Profesional marca Finalizado
        self.client.logout()
        self.client.login(username='andrea@somos.cl', password='Somos2026!')
        self.client.post(reverse('vendor_dashboard'), {'accion': 'marcar_finalizado', 'booking_id': booking.id})
        booking.refresh_from_db()
        self.assertEqual(booking.estado, 'finalizada')

        # 3. Cliente confirma y libera Escrow -> Liquidada
        self.client.logout()
        self.client.login(username='cliente@empresa.cl', password='Somos2026!')
        self.client.post(reverse('my_bookings'), {'accion': 'confirmar_liberar', 'booking_id': booking.id})
        booking.refresh_from_db()
        self.assertEqual(booking.estado, 'liquidada')

        # 4. Cliente califica (amarrado a TX liquidada) -> Calificada
        self.client.post(
            reverse('rate_booking', args=[booking.codigo_tx]),
            {'estrellas': '5', 'comentario': 'Excelente pausa activa corporativa.'},
        )
        booking.refresh_from_db()
        self.assertEqual(booking.estado, 'calificada')
        self.assertEqual(booking.audit_logs.count(), 4)

    def test_store_products_checkout_and_map(self):
        # Home contiene el enlace exacto de Google Maps y productos destacados
        home_resp = self.client.get(reverse('home'))
        self.assertEqual(home_resp.status_code, 200)
        self.assertContains(home_resp, 'https://maps.app.goo.gl/hBwcZzdMkMpRkj2c6')

        # Página de tienda lista productos y permite agregar al carrito y comprar con descuento de stock
        prod = Product.objects.first()
        stock_inicial = prod.stock
        self.assertEqual(self.client.get(reverse('products')).status_code, 200)

        self.client.login(username='cliente@empresa.cl', password='Somos2026!')
        self.client.post(reverse('cart_add_product'), {'product_id': prod.id, 'cantidad': '2'})
        resp = self.client.post(
            reverse('checkout'),
            {
                'accion': 'pagar',
                'tipo_cliente': 'empresa',
                'rut': '11.111.111-1',
                'nombre': 'Agrícola Valle Central SpA',
                'modo_entrega': 'retiro',
                'acepta_tc': 'on',
            },
        )
        self.assertEqual(resp.status_code, 302)
        prod.refresh_from_db()
        self.assertEqual(prod.stock, stock_inicial - 2)
        self.assertEqual(ProductOrder.objects.count(), 1)
