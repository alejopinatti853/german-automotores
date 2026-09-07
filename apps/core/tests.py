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
        self.assertIn('featured_vehicles', response.context)
        self.assertIn('brands', response.context)

    def test_about_page(self):
        response = self.client.get(reverse('core:about'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Sobre Nosotros')

    def test_contact_page(self):
        response = self.client.get(reverse('core:contact'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Contacto y Ubicación')
