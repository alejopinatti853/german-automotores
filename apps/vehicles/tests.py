from django.test import TestCase
from django.urls import reverse
from apps.vehicles.models import Brand, Vehicle
from decimal import Decimal

class VehicleModelAndViewsTestCase(TestCase):
    def setUp(self):
        self.toyota = Brand.objects.create(name='Toyota')
        self.ford = Brand.objects.create(name='Ford')

        self.hilux = Vehicle.objects.create(
            title='Toyota Hilux SRV 4x4',
            brand=self.toyota,
            model_name='Hilux',
            version='SRV',
            year=2021,
            mileage=45000,
            price=Decimal('38000000.00'),
            fuel_type=Vehicle.FuelType.DIESEL,
            transmission=Vehicle.Transmission.AUTOMATICA,
            body_type=Vehicle.BodyType.PICKUP,
            status=Vehicle.Status.AVAILABLE,
            is_featured=True
        )

        self.ranger = Vehicle.objects.create(
            title='Ford Ranger XLT',
            brand=self.ford,
            model_name='Ranger',
            version='XLT',
            year=2019,
            mileage=85000,
            price=Decimal('29000000.00'),
            fuel_type=Vehicle.FuelType.DIESEL,
            transmission=Vehicle.Transmission.MANUAL,
            body_type=Vehicle.BodyType.PICKUP,
            status=Vehicle.Status.AVAILABLE,
            is_featured=False
        )

    def test_vehicle_slug_generation(self):
        self.assertTrue(self.hilux.slug)
        self.assertIn('hilux', self.hilux.slug)

    def test_formatted_price_and_km(self):
        self.assertEqual(self.hilux.formatted_price, '38.000.000')
        self.assertEqual(self.hilux.formatted_km, '45.000')

    def test_whatsapp_url(self):
        url = self.hilux.get_whatsapp_url('5493581234567')
        self.assertTrue(url.startswith('https://wa.me/5493581234567?text='))
        self.assertIn('Hilux', url)

    def test_catalog_view(self):
        response = self.client.get(reverse('vehicles:catalog'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Toyota Hilux SRV 4x4')
        self.assertContains(response, 'Ford Ranger XLT')

    def test_catalog_filter_by_brand(self):
        response = self.client.get(reverse('vehicles:catalog'), {'brand': self.toyota.id})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Toyota Hilux SRV 4x4')
        self.assertNotContains(response, 'Ford Ranger XLT')

    def test_catalog_filter_by_search(self):
        response = self.client.get(reverse('vehicles:catalog'), {'search': 'Ranger'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Ford Ranger XLT')
        self.assertNotContains(response, 'Toyota Hilux SRV 4x4')

    def test_vehicle_detail_view(self):
        response = self.client.get(reverse('vehicles:detail', kwargs={'slug': self.hilux.slug}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Toyota Hilux SRV 4x4')
        self.assertContains(response, '38.000.000')
        self.assertContains(response, 'Consultar por WhatsApp')
