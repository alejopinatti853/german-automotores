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


class VehicleConditionFilterTestCase(TestCase):
    def test_filter_by_condition(self):
        from decimal import Decimal
        brand = Brand.objects.create(name='Fiat')
        Vehicle.objects.create(title='Fiat Cronos 0km', brand=brand, model_name='Cronos', year=2026,
                               mileage=0, price=Decimal('30000000'), condition=Vehicle.Condition.CERO_KM)
        Vehicle.objects.create(title='Fiat Uno usado', brand=brand, model_name='Uno', year=2015,
                               mileage=90000, price=Decimal('8000000'))
        response = self.client.get(reverse('vehicles:catalog'), {'condition': '0KM'})
        self.assertContains(response, 'Fiat Cronos 0km')
        self.assertNotContains(response, 'Fiat Uno usado')


class FinancingAndDetailTestCase(TestCase):
    def setUp(self):
        from apps.vehicles.models import FinancingTerms
        FinancingTerms._cache = None
        self.brand = Brand.objects.create(name='Renault')
        self.vehicle = Vehicle.objects.create(
            title='Renault Sandero Stepway', brand=self.brand, model_name='Sandero', year=2019,
            mileage=60000, price=Decimal('10000000'), traction='4X2D',
            safety_equipment='2 airbags\n- ABS', comfort_equipment='')

    def test_financing_terms_singleton_and_down_payment(self):
        from apps.vehicles.models import FinancingTerms
        terms = FinancingTerms.load()
        terms.min_down_pct = 30
        terms.installment_options = '24, 12, x, 36'
        terms.save()
        self.assertEqual(FinancingTerms.objects.count(), 1)
        self.assertEqual(FinancingTerms.load().installments, [12, 24, 36])
        self.assertEqual(self.vehicle.min_down_payment, 3000000)

    def test_detail_shows_specs_equipment_and_calculator(self):
        response = self.client.get(self.vehicle.get_absolute_url())
        self.assertContains(response, 'Delantera (4x2)')
        self.assertContains(response, 'ABS')
        self.assertContains(response, 'id="financeCalc"')
        self.assertContains(response, 'Agendá tu test drive')

    def test_inquiry_without_message_gets_default(self):
        from apps.inquiries.models import Inquiry
        self.client.post(reverse('inquiries:create'), {
            'vehicle': self.vehicle.id, 'full_name': 'Ana', 'phone': '3584000000', 'message': ''})
        self.assertEqual(Inquiry.objects.get().message, 'Consulta por Renault Sandero Stepway (2019)')


class Phase5TestCase(TestCase):
    def setUp(self):
        self.brand = Brand.objects.create(name='Fiat')
        self.a = Vehicle.objects.create(title='Fiat Cronos Drive', brand=self.brand, model_name='Cronos',
                                        year=2021, mileage=30000, price=Decimal('15000000'))
        self.b = Vehicle.objects.create(title='Fiat Argo Trekking', brand=self.brand, model_name='Argo',
                                        year=2019, mileage=50000, price=Decimal('12000000'))

    def test_detail_has_open_graph(self):
        response = self.client.get(self.a.get_absolute_url())
        self.assertContains(response, 'property="og:title" content="Fiat Cronos 2021')
        self.assertContains(response, 'property="og:type" content="product"')

    def test_catalog_chips_remove_one_filter(self):
        response = self.client.get(reverse('vehicles:catalog'), {'brand': self.brand.id, 'transmission': 'MANUAL'})
        chips = response.context['active_filters']
        self.assertEqual([c['label'] for c in chips], ['Fiat', 'Manual'])
        self.assertEqual(chips[0]['remove_url'], '?transmission=MANUAL')

    def test_compare_orders_and_marks_best(self):
        response = self.client.get(reverse('vehicles:compare'), {'ids': f'{self.b.pk},x,{self.a.pk},{self.b.pk}'})
        self.assertEqual(response.context['vehicles'], [self.b, self.a])
        price_row = dict(response.context['rows'])['Precio contado']
        self.assertEqual([best for _, best in price_row], [True, False])
        self.assertContains(response, 'Fiat Argo')

    def test_compare_empty(self):
        response = self.client.get(reverse('vehicles:compare'))
        self.assertContains(response, 'Todavía no elegiste autos')
