from django.test import TestCase
from django.urls import reverse
from apps.vehicles.models import Brand, Vehicle
from apps.inquiries.models import Inquiry, WhatsAppClick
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

    def test_whatsapp_redirect_records_click_not_inquiry(self):
        url = reverse('inquiries:whatsapp_redirect', kwargs={'vehicle_id': self.vehicle.id})
        response = self.client.get(url, HTTP_USER_AGENT='Mozilla/5.0 (Linux; Android 14) Chrome/120.0')
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith('https://wa.me/'))
        self.assertEqual(WhatsAppClick.objects.filter(vehicle=self.vehicle).count(), 1)
        self.assertEqual(Inquiry.objects.count(), 0)

    def test_whatsapp_redirect_ignores_bots(self):
        url = reverse('inquiries:whatsapp_redirect', kwargs={'vehicle_id': self.vehicle.id})
        for ua in ['WhatsApp/2.23.20.0', 'facebookexternalhit/1.1', 'Googlebot/2.1', '']:
            response = self.client.get(url, HTTP_USER_AGENT=ua)
            self.assertEqual(response.status_code, 302)
        self.assertEqual(WhatsAppClick.objects.count(), 0)
