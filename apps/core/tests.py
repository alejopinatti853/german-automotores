from django.test import TestCase
from django.urls import reverse
from apps.vehicles.models import Brand, Vehicle
from decimal import Decimal

class CoreViewsTestCase(TestCase):
    def setUp(self):
        self.brand = Brand.objects.create(name='Toyota')
        self.vehicle = Vehicle.objects.create(
            title='Toyota Corolla 2021',
            brand=self.brand,
            model_name='Corolla',
            year=2021,
            mileage=30000,
            price=Decimal('25000000.00'),
            is_featured=True,
            status=Vehicle.Status.AVAILABLE
        )

    def test_home_page_status_code_and_context(self):
        response = self.client.get(reverse('core:home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Germán')
        self.assertContains(response, 'Río Cuarto')
        self.assertEqual([v.pk for v in response.context['home_vehicles']], [self.vehicle.pk])
        self.assertEqual(response.context['body_shortcuts'][0]['count'], 1)
        self.assertIn('brands', response.context)

    def test_about_page(self):
        response = self.client.get(reverse('core:about'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Cómo comprar')

    def test_contact_page(self):
        response = self.client.get(reverse('core:contact'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Dejanos tu consulta')

    def test_home_with_external_image_only(self):
        """La home no debe romperse si la foto de portada es solo una URL externa."""
        from apps.vehicles.models import VehicleImage
        VehicleImage.objects.create(
            vehicle=self.vehicle,
            external_url='https://images.example.com/corolla.jpg',
            is_cover=True,
        )
        response = self.client.get(reverse('core:home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'https://images.example.com/corolla.jpg')


class DemoModeTestCase(TestCase):
    def test_demo_on_shows_bar_and_blocks_indexing(self):
        from django.test import override_settings
        with override_settings(DEMO_MODE=True):
            response = self.client.get(reverse('core:home'))
            self.assertContains(response, 'Versión de demostración')
            self.assertEqual(response['X-Robots-Tag'], 'noindex, nofollow')
            self.assertContains(self.client.get('/robots.txt'), 'Disallow: /')

    def test_demo_off_is_clean(self):
        from django.test import override_settings
        with override_settings(DEMO_MODE=False):
            response = self.client.get(reverse('core:home'))
            self.assertNotContains(response, 'Versión de demostración')
            self.assertFalse(response.has_header('X-Robots-Tag'))
            self.assertContains(self.client.get('/robots.txt'), 'Disallow: /admin/')
