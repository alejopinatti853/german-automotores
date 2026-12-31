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

    def test_detail_shows_specs_and_equipment(self):
        response = self.client.get(self.vehicle.get_absolute_url())
        self.assertContains(response, 'Delantera (4x2)')
        self.assertContains(response, 'ABS')
        self.assertNotContains(response, 'test drive')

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

    def test_financing_can_be_hidden(self):
        from apps.vehicles.models import FinancingTerms
        for url in (reverse('vehicles:catalog'), self.a.get_absolute_url(), reverse('core:home')):
            self.assertContains(self.client.get(url), 'Anticipo')
        terms = FinancingTerms.load()
        terms.enabled = False
        terms.save()
        for url in (reverse('vehicles:catalog'), self.a.get_absolute_url(), reverse('core:home'), reverse('core:about')):
            response = self.client.get(url)
            self.assertNotContains(response, 'nticipo')
            self.assertNotContains(response, 'cuotas')
        # El precio contado se sigue viendo
        self.assertContains(self.client.get(self.a.get_absolute_url()), '15.000.000')

    def test_card_shows_photo_strip_only_with_several_photos(self):
        from apps.vehicles.models import VehicleImage
        VehicleImage.objects.create(vehicle=self.a, external_url='https://example.com/1.jpg', is_cover=True)
        response = self.client.get(reverse('vehicles:catalog'))
        self.assertNotContains(response, 'data-card-gallery')
        VehicleImage.objects.create(vehicle=self.a, external_url='https://example.com/2.jpg')
        response = self.client.get(reverse('vehicles:catalog'))
        self.assertContains(response, 'data-card-gallery', count=1)
        self.assertContains(response, 'https://example.com/2.jpg')

    def test_catalog_chips_remove_one_filter(self):
        response = self.client.get(reverse('vehicles:catalog'), {'brand': self.brand.id, 'transmission': 'MANUAL'})
        chips = response.context['active_filters']
        self.assertEqual([c['label'] for c in chips], ['Fiat', 'Manual'])
        self.assertEqual(chips[0]['remove_url'], '?transmission=MANUAL')

    def test_catalog_body_tabs_count_and_keep_other_filters(self):
        self.a.body_type = 'SEDAN'
        self.a.save()
        self.b.body_type = 'HATCHBACK'
        self.b.save()
        response = self.client.get(reverse('vehicles:catalog'), {'body_type': 'SEDAN', 'order': 'price_asc'})
        tabs = {t['label']: t for t in response.context['body_tabs']}
        self.assertEqual(tabs['Todos']['count'], 2)
        self.assertTrue(tabs['Sedán']['active'])
        self.assertEqual(tabs['Hatchback']['url'], '?order=price_asc&body_type=HATCHBACK')
        self.assertNotIn('Pick-up', tabs)
        self.assertEqual(len(response.context['vehicles']), 1)

    def test_old_compare_link_goes_to_catalog(self):
        response = self.client.get('/catalogo/comparar/?ids=1,2')
        self.assertRedirects(response, reverse('vehicles:catalog'), fetch_redirect_response=False)


class AdminUsabilityTestCase(TestCase):
    def setUp(self):
        import tempfile
        from django.contrib.auth.models import User
        from django.test import override_settings
        self.media = tempfile.mkdtemp()
        self._override = override_settings(MEDIA_ROOT=self.media)
        self._override.enable()
        self.user = User.objects.create_superuser('jefe', 'jefe@example.com', None)
        self.client.force_login(self.user)
        self.brand = Brand.objects.create(name='Toyota')

    def tearDown(self):
        import shutil
        self._override.disable()
        shutil.rmtree(self.media, ignore_errors=True)

    def _png(self, name):
        import io
        from PIL import Image
        from django.core.files.uploadedfile import SimpleUploadedFile
        buf = io.BytesIO()
        Image.new('RGB', (40, 25), (30, 60, 200)).save(buf, 'PNG')
        return SimpleUploadedFile(name, buf.getvalue(), content_type='image/png')

    def test_dashboard_loads(self):
        from apps.inquiries.models import Inquiry
        Inquiry.objects.create(full_name='Ana Pérez', phone='358 15 4123456', message='Hola')
        response = self.client.get(reverse('admin:index'))
        self.assertContains(response, 'Consultas sin responder')
        self.assertContains(response, '/responder/')

    def test_add_vehicle_with_multiple_photos_and_auto_title(self):
        data = {
            'brand': self.brand.pk, 'model_name': 'Etios', 'version': 'XLS 1.5', 'year': 2018,
            'mileage': 70000, 'price': '9500000', 'currency': 'ARS', 'condition': 'USADO', 'status': 'AVAILABLE',
            'fuel_type': 'NAFTA', 'transmission': 'MANUAL', 'body_type': 'SEDAN', 'doors': 4,
            'title': '', 'images-TOTAL_FORMS': 0, 'images-INITIAL_FORMS': 0,
            'images-MIN_NUM_FORMS': 0, 'images-MAX_NUM_FORMS': 1000,
            'new_photos': [self._png('a.png'), self._png('b.png')],
        }
        response = self.client.post(reverse('admin:vehicles_vehicle_add'), data)
        self.assertEqual(response.status_code, 302, getattr(response, 'context', None) and response.context['adminform'].form.errors)
        vehicle = Vehicle.objects.get(model_name='Etios')
        self.assertEqual(vehicle.title, 'Toyota Etios XLS 1.5')
        self.assertEqual(vehicle.images.count(), 2)
        self.assertEqual(vehicle.images.filter(is_cover=True).count(), 1)

    def test_mark_sold_from_list_leaves_home(self):
        v = Vehicle.objects.create(brand=self.brand, model_name='Yaris', year=2020, mileage=1, price=Decimal('1'), is_featured=True)
        response = self.client.post(reverse('admin:vehicles_vehicle_changelist'), {
            'form-TOTAL_FORMS': '1', 'form-INITIAL_FORMS': '1', 'form-MIN_NUM_FORMS': '0', 'form-MAX_NUM_FORMS': '1000',
            'form-0-id': v.pk, 'form-0-status': 'SOLD', 'form-0-is_featured': 'on', '_save': 'Guardar',
        })
        self.assertEqual(response.status_code, 302)
        v.refresh_from_db()
        self.assertEqual((v.status, v.is_featured), ('SOLD', False))

    def test_simple_admin_pages(self):
        Vehicle.objects.create(brand=self.brand, model_name='Yaris', year=2020, mileage=1, price=Decimal('1'))
        response = self.client.get(reverse('admin:vehicles_vehicle_changelist'))
        self.assertContains(response, 'class="ga-tabs"')
        self.assertContains(response, '+ Cargar unidad')
        self.assertNotContains(response, 'id="changelist-filter"')
        self.assertContains(self.client.get(reverse('admin:inquiries_inquiry_changelist')), 'Sin responder')
        response = self.client.get(reverse('admin:vehicles_vehicle_add'))
        self.assertNotContains(response, 'name="_addanother"')
        self.assertContains(response, 'class="ga-nav"')

    def test_financing_changelist_opens_form(self):
        response = self.client.get(reverse('admin:vehicles_financingterms_changelist'))
        self.assertEqual(response.status_code, 302)
        self.assertContains(self.client.get(response.url), 'Ejemplo con estos valores')


class InquiryWhatsAppNumberTestCase(TestCase):
    def test_number_formats(self):
        from apps.inquiries.models import Inquiry
        cases = {
            '358 15 4123456': '5493584123456',
            '0358-154123456': '5493584123456',
            '3584123456': '5493584123456',
            '+54 9 358 412-3456': '5493584123456',
            '011 15 2345 6789': '5491123456789',
            '123': '',
        }
        for raw, expected in cases.items():
            self.assertEqual(Inquiry(phone=raw).whatsapp_number, expected, raw)


class UsefulExtrasTestCase(TestCase):
    """Dirección, dólares, datos para Google, visitas, vendidos e imagen para Instagram."""

    def setUp(self):
        from apps.vehicles.models import VehicleImage
        self.brand = Brand.objects.create(name='Toyota')
        self.pesos = Vehicle.objects.create(title='Toyota Etios', brand=self.brand, model_name='Etios', year=2018,
                                            mileage=60000, price=Decimal('15000000'))
        self.dolares = Vehicle.objects.create(title='Toyota Hilux', brand=self.brand, model_name='Hilux', year=2022,
                                              mileage=30000, price=Decimal('30000'), currency='USD')
        VehicleImage.objects.create(vehicle=self.dolares, external_url='https://example.com/a.jpg', is_cover=True)

    def test_address_and_map_on_contact(self):
        response = self.client.get(reverse('core:contact'))
        self.assertContains(response, 'Ing. Manuel Pizarro 234')
        self.assertContains(response, 'output=embed')
        self.assertContains(response, 'google.com/maps/dir/')

    def test_usd_price_shows_and_sorts_in_pesos(self):
        response = self.client.get(reverse('vehicles:catalog') + '?order=price_desc')
        self.assertContains(response, 'US$ 30.000')
        names = [v.pk for v in response.context['vehicles']]
        self.assertEqual(names[0], self.dolares.pk)  # 30.000 US$ × 1500 > 15 millones
        response = self.client.get(reverse('vehicles:catalog') + '?max_price=20000000')
        self.assertEqual([v.pk for v in response.context['vehicles']], [self.pesos.pk])
        self.assertIn('US%24%2030.000', self.dolares.get_whatsapp_url())

    def test_google_data_sitemap_and_icons(self):
        response = self.client.get(self.dolares.get_absolute_url())
        self.assertContains(response, '"@type": "AutoDealer"')
        self.assertContains(response, '"@type": "Car"')
        self.assertContains(response, '"priceCurrency": "USD"')
        self.assertContains(response, 'img/favicon-32.png')
        home = self.client.get(reverse('core:home'))
        self.assertContains(home, 'og-default.png')
        sitemap = self.client.get('/sitemap.xml')
        self.assertContains(sitemap, self.dolares.get_absolute_url())

    def test_visits_count_once_per_person(self):
        url = self.pesos.get_absolute_url()
        self.client.get(url, HTTP_USER_AGENT='Mozilla/5.0')
        self.client.get(url, HTTP_USER_AGENT='Mozilla/5.0')
        self.client.get(url, HTTP_USER_AGENT='Googlebot/2.1')
        self.pesos.refresh_from_db()
        self.assertEqual(self.pesos.view_count, 1)

    def test_recently_sold_needs_two_with_photos(self):
        from apps.vehicles.models import VehicleImage
        self.assertNotContains(self.client.get(reverse('core:home')), 'Vendidos recientemente')
        self.dolares.status = 'SOLD'
        self.dolares.save()
        other = Vehicle.objects.create(title='Toyota Corolla', brand=self.brand, model_name='Corolla', year=2019,
                                       mileage=1, price=Decimal('1'), status='SOLD')
        VehicleImage.objects.create(vehicle=other, external_url='https://example.com/b.jpg')
        response = self.client.get(reverse('core:home'))
        self.assertContains(response, 'Vendidos recientemente')
        self.assertContains(response, 'Vendido en')

    def test_instagram_image_page(self):
        from django.contrib.auth.models import User
        self.client.force_login(User.objects.create_superuser('a', 'a@a.com', 'x'))
        response = self.client.get(reverse('admin:vehicles_vehicle_story', args=[self.dolares.pk]))
        self.assertContains(response, 'storyCanvas')
        self.assertContains(response, 'US$ 30.000')
        change = self.client.get(reverse('admin:vehicles_vehicle_change', args=[self.dolares.pk]))
        self.assertContains(change, 'Publicar en redes')
        self.assertContains(response, 'Precio contado: US$ 30.000')
        self.assertContains(response, 'Tomamos tu usado.')


class MarketplaceHelpTestCase(TestCase):
    def setUp(self):
        from django.contrib.auth.models import User
        self.client.force_login(User.objects.create_superuser('mk', 'mk@m.com', 'x'))
        self.brand = Brand.objects.create(name='Toyota')
        self.car = Vehicle.objects.create(brand=self.brand, model_name='Hilux', version='SRV', year=2022, mileage=30000,
                                          price=Decimal('30000'), currency='USD', body_type='PICKUP', color='Blanco',
                                          safety_equipment='6 airbags')

    def _get(self, vehicle):
        return self.client.get(reverse('admin:vehicles_vehicle_marketplace', args=[vehicle.pk]))

    def test_fields_ready_to_copy(self):
        response = self._get(self.car)
        self.assertContains(response, 'data-copy="30000"', count=2)  # kilómetros y precio, sin puntos
        self.assertContains(response, 'data-copy="', count=4)  # el resto se elige de una lista
        self.assertContains(response, 'US$ 30.000')
        self.assertContains(response, 'revisá que Facebook no lo tome como pesos')
        self.assertContains(response, 'facebook.com/marketplace/create/vehicle')

    def test_description_has_no_links_or_hashtags_and_names_the_agency(self):
        text = self._get(self.car).context['description']
        self.assertNotIn('http', text)
        self.assertNotIn('#', text)
        self.assertIn('- 6 airbags', text)
        self.assertIn('agencia de Río Cuarto', text)
        self.assertIn('+54 9 358 415-6833', text)

    def test_financing_off_is_not_mentioned(self):
        from apps.vehicles.models import FinancingTerms
        self.assertIn('Anticipo desde', self._get(self.car).context['description'])
        terms = FinancingTerms.load()
        terms.enabled = False
        terms.save()
        self.addCleanup(setattr, FinancingTerms, '_cache', None)
        self.assertNotIn('Anticipo', self._get(self.car).context['description'])

    def test_third_party_photos_are_left_out(self):
        from apps.vehicles.models import VehicleImage
        own = VehicleImage.objects.create(vehicle=self.car, external_url='https://example.com/a.jpg')
        VehicleImage.objects.create(vehicle=self.car, external_url='https://example.com/b.jpg', credit='Otro, CC BY')
        response = self._get(self.car)
        self.assertEqual(response.context['photos'], [own])
        self.assertContains(response, 'ilustrativa')

    def test_photo_limit(self):
        from apps.vehicles.models import VehicleImage
        for i in range(22):
            VehicleImage.objects.create(vehicle=self.car, external_url=f'https://example.com/{i}.jpg', order=i)
        self.assertEqual(len(self._get(self.car).context['photos']), 20)

    def test_moto_has_no_body_field(self):
        moto = Vehicle.objects.create(brand=self.brand, model_name='Tornado', year=2020, mileage=1, price=Decimal('1'),
                                      body_type='MOTO_ENDURO', displacement=250)
        fields = {f['label']: f['value'] for f in self._get(moto).context['fields']}
        self.assertEqual(fields['Tipo de vehículo'], 'Motocicleta')
        self.assertNotIn('Carrocería', fields)

    def test_sold_warns_and_login_is_required(self):
        self.car.status = 'SOLD'
        self.car.save()
        self.assertContains(self._get(self.car), 'figura como vendida')
        self.client.logout()
        self.assertEqual(self._get(self.car).status_code, 302)

    def test_linked_from_vehicle_and_social_pages(self):
        url = reverse('admin:vehicles_vehicle_marketplace', args=[self.car.pk])
        for name in ('admin:vehicles_vehicle_change', 'admin:vehicles_vehicle_story'):
            self.assertContains(self.client.get(reverse(name, args=[self.car.pk])), url)


class MobileAdminTestCase(TestCase):
    def setUp(self):
        from django.contrib.auth.models import User
        from apps.inquiries.models import Inquiry
        self.client.force_login(User.objects.create_superuser('m', 'm@m.com', 'x'))
        self.inquiry = Inquiry.objects.create(full_name='Ana', phone='3584123456', message='Hola')

    def test_reply_opens_whatsapp_and_marks_answered(self):
        response = self.client.get(reverse('admin:inquiries_inquiry_reply', args=[self.inquiry.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith('https://wa.me/5493584123456'))
        self.inquiry.refresh_from_db()
        self.assertTrue(self.inquiry.is_contacted)

    def test_nav_has_icons_for_the_phone_bar(self):
        response = self.client.get(reverse('admin:index'))
        self.assertContains(response, 'class="ga-nav-icon"')
        self.assertContains(response, reverse('admin:inquiries_inquiry_reply', args=[self.inquiry.pk]))


class ExternalPhotoSafetyTestCase(TestCase):
    def test_only_public_http_urls_are_fetched(self):
        from apps.vehicles.admin import _is_public_http_url
        self.assertFalse(_is_public_http_url('file:///etc/passwd'))
        self.assertFalse(_is_public_http_url('http://127.0.0.1/admin/'))
        self.assertFalse(_is_public_http_url('http://169.254.169.254/latest/meta-data/'))
        self.assertFalse(_is_public_http_url('http://10.0.0.5/x.jpg'))
        self.assertFalse(_is_public_http_url('ftp://example.com/a.jpg'))


class NewArrivalBadgeTestCase(TestCase):
    def test_new_arrival_badge_only_first_week(self):
        from datetime import timedelta
        from django.utils import timezone
        brand = Brand.objects.create(name='Renault')
        fresh = Vehicle.objects.create(title='Renault Kwid', brand=brand, model_name='Kwid', year=2023,
                                       mileage=10000, price=Decimal('9000000'), status=Vehicle.Status.AVAILABLE)
        old = Vehicle.objects.create(title='Renault Logan', brand=brand, model_name='Logan', year=2019,
                                     mileage=60000, price=Decimal('8000000'), status=Vehicle.Status.AVAILABLE)
        Vehicle.objects.filter(pk=old.pk).update(created_at=timezone.now() - timedelta(days=10))
        old.refresh_from_db()
        self.assertTrue(fresh.is_new_arrival)
        self.assertFalse(old.is_new_arrival)
        response = self.client.get('/catalogo/')
        self.assertContains(response, 'Nuevo ingreso', count=1)


class MotosTestCase(TestCase):
    def setUp(self):
        brand = Brand.objects.create(name='Honda')
        car_brand = Brand.objects.create(name='Fiat')
        self.moto = Vehicle.objects.create(brand=brand, model_name='CB 190R', year=2022, mileage=8000,
                                           price=3500000, body_type='MOTO_CALLE', displacement=190,
                                           traction='4X4', status='AVAILABLE')
        Vehicle.objects.create(brand=brand, model_name='XR 150L', year=2021, mileage=12000, price=2800000,
                               body_type='MOTO_ENDURO', status='AVAILABLE')
        self.car = Vehicle.objects.create(brand=car_brand, model_name='Cronos', year=2020, mileage=50000,
                                          price=15000000, body_type='SEDAN', status='AVAILABLE')

    def test_moto_specs_and_no_traction(self):
        self.moto.refresh_from_db()
        self.assertTrue(self.moto.is_moto)
        self.assertEqual(self.moto.traction, '')
        self.assertEqual(self.moto.key_specs, ['190 cc', '8.000 km', 'Nafta'])
        self.assertFalse(self.car.is_moto)

    def test_catalog_motos_filter(self):
        response = self.client.get('/catalogo/?kind=MOTO')
        titles = [v.model_name for v in response.context['vehicles']]
        self.assertEqual(sorted(titles), ['CB 190R', 'XR 150L'])
        self.assertContains(response, 'Motos en stock')
        labels = [t['label'] for t in response.context['body_tabs']]
        self.assertEqual(labels, ['Todos', 'Motos', 'Calle / Naked', 'Enduro / Cross'])
        self.assertNotContains(response, 'name="transmission"')

    def test_catalog_all_groups_motos_in_one_chip(self):
        response = self.client.get('/catalogo/')
        tabs = {t['label']: t['count'] for t in response.context['body_tabs']}
        self.assertEqual(tabs, {'Todos': 3, 'Sedán': 1, 'Motos': 2})
        self.assertContains(response, 'Autos y motos en stock')

    def test_moto_detail_shows_displacement_not_doors(self):
        response = self.client.get(self.moto.get_absolute_url())
        self.assertContains(response, '190 cc')
        self.assertNotContains(response, '<dt>Puertas</dt>')
        self.assertNotContains(response, '<dt>Tracción</dt>')

    def test_home_has_motos_shortcut(self):
        response = self.client.get('/')
        labels = [s['label'] for s in response.context['body_shortcuts']]
        self.assertIn('Motos', labels)
        self.assertNotIn('Calle / Naked', labels)


class MotoAdminFormTestCase(TestCase):
    def test_add_form_groups_types_and_has_displacement(self):
        from django.contrib.auth import get_user_model
        user = get_user_model().objects.create_superuser('admin_test', 'a@example.com', 'x')
        self.client.force_login(user)
        response = self.client.get('/admin/vehicles/vehicle/add/')
        self.assertContains(response, '<optgroup label="Motos">')
        self.assertContains(response, 'data-ga-kind="MOTO_CALLE,MOTO_ENDURO,MOTO_SCOOTER"')
        self.assertContains(response, 'id="id_displacement"')
        self.assertContains(response, 'Cargar unidad')


class CatalogShowcaseTestCase(TestCase):
    def setUp(self):
        from apps.vehicles.models import VehicleImage
        brand = Brand.objects.create(name='Renault')
        self.cars = []
        for i in range(9):
            v = Vehicle.objects.create(brand=brand, model_name=f'Kwid {i}', year=2020, mileage=1000 * i,
                                       price=(i + 1) * 3_000_000, status='AVAILABLE', is_featured=i < 2)
            VehicleImage.objects.create(vehicle=v, external_url=f'https://example.com/{i}.jpg', is_cover=True)
            self.cars.append(v)

    def test_showcase_without_filters_and_not_repeated(self):
        response = self.client.get('/catalogo/')
        showcase = response.context['showcase']
        self.assertEqual(len(showcase), 5)
        self.assertTrue(all(v.is_featured for v in showcase[:2]))
        grid = list(response.context['vehicles'])
        self.assertEqual(len(grid), 4)
        self.assertFalse(set(v.pk for v in showcase) & set(v.pk for v in grid))
        self.assertEqual(response.context['total_results'], 9)
        tabs = {t['label']: t['count'] for t in response.context['body_tabs']}
        self.assertEqual(tabs['Todos'], 9)

    def test_no_showcase_with_filters(self):
        response = self.client.get('/catalogo/?brand=%d' % self.cars[0].brand_id)
        self.assertEqual(response.context['showcase'], [])
        self.assertEqual(len(response.context['vehicles']), 9)

    def test_tradein_card_after_third_vehicle(self):
        response = self.client.get('/catalogo/?brand=%d' % self.cars[0].brand_id)
        html = response.content.decode()
        self.assertEqual(html.count('class="car-card tradein-card"'), 1)
        before = html.split('tradein-card')[0]
        self.assertEqual(before.count('<article class="car-card">'), 3)

    def test_home_budget_options(self):
        response = self.client.get('/')
        options = response.context['budget_options']
        self.assertTrue(options)
        self.assertEqual(options[0]['value'], 3_000_000)
        self.assertEqual(options[0]['count'], 1)
        self.assertContains(response, 'name="max_price"')
        self.assertContains(response, 'id="tu-usado"')

    def test_detail_saves_recent(self):
        response = self.client.get(self.cars[0].get_absolute_url())
        self.assertContains(response, 'data-recent-save')
        self.assertContains(response, 'data-recent-row')

    def test_tradein_card_fills_short_grid(self):
        self.cars[-1].delete()  # 8 unidades: 5 en el mosaico y 3 en la grilla
        html = self.client.get('/catalogo/').content.decode()
        self.assertEqual(html.count('class="car-card tradein-card"'), 1)


class MobileImprovementsTestCase(TestCase):
    def setUp(self):
        brand = Brand.objects.create(name='Fiat')
        self.v = Vehicle.objects.create(brand=brand, model_name='Cronos', year=2022, mileage=1000,
                                        price=17_200_000, status='AVAILABLE')
        Vehicle.objects.create(brand=brand, model_name='Argo', year=2021, mileage=1000,
                               price=9_000_000, status='AVAILABLE')

    def test_tabbar_everywhere_but_detail(self):
        self.assertContains(self.client.get('/'), 'class="tabbar"')
        self.assertContains(self.client.get('/catalogo/'), 'class="tabbar"')
        self.assertNotContains(self.client.get(self.v.get_absolute_url()), 'class="tabbar"')

    def test_calculator_follows_financing_switch(self):
        from apps.vehicles.models import FinancingTerms
        self.assertContains(self.client.get(self.v.get_absolute_url()), 'data-calc ')
        self.addCleanup(setattr, FinancingTerms, '_cache', None)  # que no quede apagada para otros tests
        terms = FinancingTerms.load()
        terms.enabled = False
        terms.save()
        self.assertNotContains(self.client.get(self.v.get_absolute_url()), 'data-calc ')

    def test_catalog_price_select(self):
        response = self.client.get('/catalogo/?max_price=12345678')
        self.assertContains(response, '<select id="f-price" name="max_price"')
        self.assertContains(response, 'value="12345678" selected')

    def test_hours_shown_on_contact(self):
        # En Contacto el horario va en la tabla de la página (el pie no lo repite ahí)
        response = self.client.get('/contacto/')
        self.assertContains(response, 'Lunes a viernes<span class="hours-today"')
        self.assertContains(response, '9 a 13 y 16 a 20')
        self.assertNotContains(response, 'Lunes a viernes de 9 a 13')
        # En el resto del sitio el pie sí lo muestra
        self.assertContains(self.client.get('/nosotros/'), 'Lunes a viernes de 9 a 13')


class HighlightAndPriceRangesTestCase(TestCase):
    def setUp(self):
        self.brand = Brand.objects.create(name='Fiat')
        self.cars = [
            Vehicle.objects.create(title=f'Fiat Cronos {i}', brand=self.brand, model_name=f'Cronos {i}', year=2020,
                                   mileage=1000, price=Decimal(price))
            for i, price in enumerate([9_000_000, 11_000_000, 14_000_000, 18_000_000, 22_000_000, 28_000_000,
                                       35_000_000, 45_000_000, 60_000_000])
        ]

    def test_highlight_shows_only_when_chosen(self):
        catalog = self.client.get(reverse('vehicles:catalog'))
        self.assertNotContains(catalog, 'Entrega inmediata')
        car = self.cars[0]
        car.highlight = Vehicle.Highlight.ENTREGA
        car.save()
        self.assertContains(self.client.get(reverse('vehicles:catalog')), 'Entrega inmediata')
        self.assertContains(self.client.get(car.get_absolute_url()), 'Entrega inmediata')
        car.status = 'RESERVED'
        car.save()
        self.assertNotContains(self.client.get(car.get_absolute_url()), 'Entrega inmediata')

    def test_price_ranges_come_from_stock_and_filter(self):
        response = self.client.get(reverse('vehicles:catalog'))
        ranges = response.context['price_ranges']
        self.assertEqual(len(ranges), 3)
        self.assertTrue(ranges[0]['label'].startswith('Hasta $'))
        self.assertTrue(ranges[-1]['label'].startswith('Más de $'))
        self.assertEqual(sum(r['count'] for r in ranges), len(self.cars))
        filtered = self.client.get(reverse('vehicles:catalog') + ranges[0]['url'])
        self.assertTrue(filtered.context['price_ranges'][0]['active'])
        self.assertLess(filtered.context['total_results'], len(self.cars))

    def test_few_cars_hide_price_ranges(self):
        Vehicle.objects.filter(pk__in=[c.pk for c in self.cars[:5]]).delete()
        self.assertEqual(self.client.get(reverse('vehicles:catalog')).context['price_ranges'], [])


class PhotoCreditTestCase(TestCase):
    """Las fotos de terceros se marcan como ilustrativas y citan al autor una sola vez."""

    def test_credit_shown_once_per_author(self):
        from apps.vehicles.models import VehicleImage
        brand = Brand.objects.create(name='Peugeot')
        car = Vehicle.objects.create(title='Peugeot 208', brand=brand, model_name='208', year=2022,
                                     mileage=1000, price=Decimal('20000000'))
        detail = self.client.get(car.get_absolute_url())
        self.assertNotContains(detail, 'ilustrativa')
        for n in range(2):
            VehicleImage.objects.create(vehicle=car, external_url=f'https://example.com/{n}.jpg', is_cover=n == 0,
                                        order=n, credit='Autor X, CC BY 4.0', credit_url=f'https://example.com/foto{n}')
        detail = self.client.get(car.get_absolute_url())
        self.assertContains(detail, 'Fotos ilustrativas del modelo, no de esta unidad.')
        self.assertContains(detail, 'Autor X, CC BY 4.0', count=1)
