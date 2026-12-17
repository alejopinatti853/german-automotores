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
        self.assertContains(response, '<title>Nosotros |')
        self.assertContains(response, 'Cómo trabajamos')
        # Nosotros es solo identidad: nada de stock, marcas, horarios ni mapa
        for text in ('Últimos ingresos', 'Marcas en stock', 'id="schedule-data"', '<iframe', 'demo-slot'):
            self.assertNotContains(response, text)

    def test_contact_page(self):
        from django.conf import settings
        from .context_processors import _phone_display
        response = self.client.get(reverse('core:contact'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Dejanos tu consulta')
        self.assertContains(response, 'id="schedule-data"')
        self.assertContains(response, '<iframe', count=1)
        # El número aparece una sola vez: el pie no repite la columna de contacto en esta página
        self.assertContains(response, _phone_display(settings.DEALERSHIP_WHATSAPP), count=1)
        days = {row['name']: row['text'] for row in response.context['schedule']}
        self.assertEqual(days['Lunes'], '9 a 13 y 16 a 20')
        self.assertEqual(days['Sábado'], '9 a 13')
        self.assertEqual(days['Domingo'], 'Cerrado')

    def test_parse_schedule(self):
        from .hours import parse_schedule, schedule_rows
        week = parse_schedule('1-5 09:00-13:00 16:30-20:00; 6 9:00-13:00; 9 10:00-12:00; 7 basura')
        self.assertEqual(week[0], [('09:00', '13:00'), ('16:30', '20:00')])
        self.assertEqual(week[5], [('09:00', '13:00')])
        self.assertEqual(week[6], [])
        self.assertEqual(schedule_rows('3 08:30-12:00')[2]['text'], '8:30 a 12')

    def test_schedule_groups(self):
        from .hours import schedule_groups, schedule_rows
        groups = schedule_groups(schedule_rows('1-5 09:00-13:00 16:00-20:00; 6 09:00-13:00'))
        self.assertEqual([(g['label'], g['text'], g['first'], g['last']) for g in groups], [
            ('Lunes a viernes', '9 a 13 y 16 a 20', 0, 4),
            ('Sábado', '9 a 13', 5, 5),
            ('Domingo', 'Cerrado', 6, 6),
        ])
        self.assertEqual(schedule_groups(schedule_rows('6-7 10:00-13:00'))[1]['label'], 'Sábado y domingo')
        self.assertEqual(schedule_rows('')[0]['text'], 'Cerrado')

    def test_contact_form_topic_goes_into_message(self):
        from apps.inquiries.models import Inquiry
        self.client.post(reverse('inquiries:create'), {
            'full_name': 'Prueba', 'phone': '3581234567', 'topic': 'usado', 'message': 'Tengo un Gol 2015',
        })
        inquiry = Inquiry.objects.latest('created_at')
        self.assertEqual(inquiry.message, 'Motivo: Cotizar mi usado\nTengo un Gol 2015')
        self.assertEqual(inquiry.source, 'CONTACT_FORM')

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


class HeroCarouselTestCase(TestCase):
    def test_home_shows_several_cars_in_carousel(self):
        from apps.vehicles.models import Brand, Vehicle, VehicleImage
        brand = Brand.objects.create(name='Fiat')
        for i in range(3):
            v = Vehicle.objects.create(title=f'Fiat Cronos {i}', brand=brand, model_name=f'Cronos {i}', year=2020 + i,
                                       mileage=1000, price=1000000, status=Vehicle.Status.AVAILABLE)
            VehicleImage.objects.create(vehicle=v, external_url=f'https://example.com/{i}.jpg', is_cover=True)
        response = self.client.get('/')
        self.assertEqual(len(response.context['hero_vehicles']), 3)
        self.assertContains(response, 'data-hero-carousel')
        self.assertContains(response, 'data-hero-go="2"')


class AntislopFixesTestCase(TestCase):
    def test_404_page_offers_catalog_and_whatsapp(self):
        response = self.client.get('/esta-pagina-no-existe/')
        self.assertEqual(response.status_code, 404)
        self.assertContains(response, 'No encontramos esa página', status_code=404)
        self.assertContains(response, '/catalogo/', status_code=404)
        self.assertContains(response, 'wa.me/', status_code=404)

    def test_500_page_renders_without_site_context(self):
        from django.template.loader import render_to_string
        html = render_to_string('500.html')
        self.assertIn('Algo falló de nuestro lado', html)
        self.assertIn('href="/"', html)

    def test_carousel_has_pause_button(self):
        from apps.vehicles.models import Brand, Vehicle, VehicleImage
        brand = Brand.objects.create(name='Ford')
        for i in range(2):
            v = Vehicle.objects.create(title=f'Ford Ka {i}', brand=brand, model_name=f'Ka {i}', year=2019,
                                       mileage=1000, price=1000000, status=Vehicle.Status.AVAILABLE)
            VehicleImage.objects.create(vehicle=v, external_url=f'https://example.com/{i}.jpg', is_cover=True)
        self.assertContains(self.client.get('/'), 'data-hero-pause')


class TradeInPageTestCase(TestCase):
    def test_page_and_nav(self):
        response = self.client.get('/tu-usado/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<h1 class="page-title">Cotizá tu usado</h1>', html=False)
        self.assertContains(response, 'data-tradein=')
        self.assertContains(response, 'name="estado"')
        home = self.client.get('/')
        self.assertContains(home, 'href="/tu-usado/"')

    def test_preselects_unit(self):
        from apps.vehicles.models import Brand, Vehicle
        v = Vehicle.objects.create(brand=Brand.objects.create(name='Ford'), model_name='Ranger', year=2021,
                                   mileage=1, price=1, status='AVAILABLE')
        response = self.client.get(f'/tu-usado/?unidad={v.pk}')
        self.assertContains(response, 'value="Ford Ranger 2021" selected')

    def test_in_sitemap(self):
        self.assertContains(self.client.get('/sitemap.xml'), '/tu-usado/')


class AgencyTextTestCase(TestCase):
    def test_about_shows_editable_text(self):
        from apps.vehicles.models import AgencyInfo
        self.assertContains(self.client.get('/nosotros/'), 'toma de permutas')
        info = AgencyInfo.load()
        info.about_text = 'Abrimos en 2010.\n\nAtiende Germán.'
        info.save()
        response = self.client.get('/nosotros/')
        self.assertContains(response, '<p>Abrimos en 2010.</p>')
        self.assertNotContains(response, 'toma de permutas')

    def test_admin_opens_agency_form(self):
        from django.contrib.auth.models import User
        User.objects.create_superuser('admin', 'a@a.com', 'x')
        self.client.login(username='admin', password='x')
        response = self.client.get('/admin/vehicles/agencyinfo/', follow=True)
        self.assertContains(response, 'Texto de la agencia')


class SavedCarsTestCase(TestCase):
    """Corazón para guardar autos: página propia y botón en cada tarjeta."""

    def test_saved_page_renders_and_is_not_indexed(self):
        response = self.client.get(reverse('core:saved'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-saved-list')
        self.assertContains(response, '<meta name="robots" content="noindex">', html=False)

    def test_nav_links_to_saved(self):
        response = self.client.get(reverse('core:home'))
        self.assertContains(response, reverse('core:saved'))

    def test_cards_and_detail_have_heart_button(self):
        brand = Brand.objects.create(name='Fiat')
        v = Vehicle.objects.create(title='Fiat Cronos', brand=brand, model_name='Cronos', year=2022,
                                   mileage=1000, price=1000000, status=Vehicle.Status.AVAILABLE)
        catalog = self.client.get(reverse('vehicles:catalog'))
        self.assertContains(catalog, f'data-fav data-url="{v.get_absolute_url()}"')
        detail = self.client.get(v.get_absolute_url())
        self.assertContains(detail, 'data-fav-label')
