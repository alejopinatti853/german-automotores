from django.test import TestCase
from django.urls import reverse
from apps.vehicles.models import Brand, Vehicle
from apps.inquiries.models import Inquiry
from decimal import Decimal

class InquiryViewsTestCase(TestCase):
    def setUp(self):
        self.brand = Brand.objects.create(name='Volkswagen')
        self.vehicle = Vehicle.objects.create(
            title='Volkswagen Gol Trend',
            brand=self.brand,
            model_name='Gol Trend',
            year=2018,
            mileage=70000,
            price=Decimal('12000000.00'),
            status=Vehicle.Status.AVAILABLE
        )

    def test_create_inquiry_for_vehicle(self):
        post_data = {
            'vehicle': self.vehicle.id,
            'full_name': 'Martín Gómez',
            'phone': '3584123456',
            'email': 'martin@ejemplo.com',
            'message': 'Hola, ¿reciben permutas?',
        }
        response = self.client.post(reverse('inquiries:create'), post_data)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Inquiry.objects.count(), 1)
        inquiry = Inquiry.objects.first()
        self.assertEqual(inquiry.full_name, 'Martín Gómez')
        self.assertEqual(inquiry.vehicle, self.vehicle)
        self.assertEqual(inquiry.source, 'CATALOG_DETAIL')

    def test_whatsapp_redirect_records_lead(self):
        response = self.client.get(reverse('inquiries:whatsapp_redirect', kwargs={'vehicle_id': self.vehicle.id}))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith('https://wa.me/'))
        self.assertEqual(Inquiry.objects.count(), 1)
        inquiry = Inquiry.objects.first()
        self.assertEqual(inquiry.source, 'WHATSAPP_REDIRECT')
