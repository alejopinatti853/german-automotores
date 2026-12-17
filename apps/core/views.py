from django.conf import settings
from django.db.models import Count
from django.http import HttpResponse
from django.urls import reverse
from django.views.generic import TemplateView
from apps.vehicles.models import Vehicle, Brand
from .utils import absolute_image_url

class HomeView(TemplateView):
    template_name = 'core/home.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        available = Vehicle.objects.filter(status='AVAILABLE').select_related('brand').prefetch_related('images')

        # Carrusel de portada: hasta 5 autos con foto, primero los destacados y después los últimos ingresos
        candidates = list(available.order_by('-is_featured', '-created_at')[:12])
        hero_vehicles = [v for v in candidates if v.cover_image][:5]
        hero = hero_vehicles[0] if hero_vehicles else None
        context['hero_vehicles'] = hero_vehicles
        context['hero_vehicle'] = hero
        if hero:
            context['og_image'] = absolute_image_url(self.request, hero.cover_image)

        # Grilla: destacados primero y después los últimos ingresos, sin repetir el del hero
        context['home_vehicles'] = [v for v in candidates if v != hero][:8]

        # Accesos por tipo, solo los que hay en stock (las motos juntas en un solo acceso)
        counts = dict(available.order_by().values_list('body_type').annotate(n=Count('id')))
        catalog_url = reverse('vehicles:catalog')
        context['body_shortcuts'] = [
            {'label': label, 'count': counts[value], 'url': f'{catalog_url}?body_type={value}'}
            for value, label in Vehicle.BodyType.choices if counts.get(value) and value not in Vehicle.MOTO_TYPES
        ]
        moto_count = sum(counts.get(value, 0) for value in Vehicle.MOTO_TYPES)
        if moto_count:
            context['body_shortcuts'].append({'label': 'Motos', 'count': moto_count, 'url': f'{catalog_url}?kind=MOTO'})
        context['brands'] = Brand.objects.filter(vehicles__status='AVAILABLE').distinct().order_by('name')
        context['brand_strip'] = brand_strip(available, catalog_url)

        # Fotos para las tarjetas "Tomamos tu usado" y "Financiación" (de autos del stock, sin repetir el carrusel)
        extra = [v for v in candidates if v not in hero_vehicles and v.cover_image] or hero_vehicles[::-1]
        context['promo_photos'] = [v.cover_image.best_url for v in extra[:2]]
        context['budget_options'] = budget_options(available)
        context['total_stock'] = sum(counts.values())

        # Vendidos recientemente (solo con foto y si hay al menos dos: da confianza, no relleno)
        sold = [v for v in Vehicle.objects.filter(status='SOLD').select_related('brand')
                .prefetch_related('images').order_by('-updated_at')[:8] if v.cover_image][:3]
        context['recently_sold'] = sold if len(sold) >= 2 else []
        return context

def brand_strip(available, catalog_url):
    """Marcas con unidades en stock, con su logo si está en static/img/brands (si no, va el nombre)."""
    import unicodedata
    from pathlib import Path
    logos_dir = Path(settings.BASE_DIR) / 'static' / 'img' / 'brands'
    rows = (available.order_by().values('brand__id', 'brand__name')
            .annotate(n=Count('id')).order_by('-n', 'brand__name'))
    out = []
    for row in rows:
        name = row['brand__name']
        slug = unicodedata.normalize('NFKD', name).encode('ascii', 'ignore').decode().lower()
        slug = ''.join(ch for ch in slug if ch.isalnum())
        out.append({
            'name': name, 'count': row['n'], 'url': f"{catalog_url}?brand={row['brand__id']}",
            'logo': f'img/brands/{slug}.svg' if (logos_dir / f'{slug}.svg').exists() else '',
        })
    return out


def budget_options(available):
    """Topes de presupuesto para el buscador de la portada, solo los que suman unidades nuevas."""
    from apps.vehicles.views import with_price_ars
    prices = sorted(float(p) for p in with_price_ars(available.order_by()).values_list('price_ars', flat=True))
    options, last = [], 0
    for millions in (3, 5, 8, 10, 12, 15, 20, 25, 30, 40, 50, 75, 100, 150):
        top = millions * 1_000_000
        count = sum(1 for p in prices if p <= top)
        if count > last and count < len(prices):
            options.append({'value': top, 'label': f'Hasta $ {millions} millones', 'count': count})
            last = count
    return options


class SavedView(TemplateView):
    """Autos guardados con el corazón: la lista vive en el navegador de la persona, la página solo la muestra."""
    template_name = 'core/saved.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Para la lista vacía: lo último que entró al stock, así la persona tiene por dónde seguir
        context['latest_vehicles'] = (Vehicle.objects.filter(status='AVAILABLE').select_related('brand')
                                      .prefetch_related('images').order_by('-created_at')[:4])
        return context


class AboutView(TemplateView):
    template_name = 'core/about.html'

    def get_context_data(self, **kwargs):
        # Nosotros: solo el texto de la agencia (editable en el panel); stock, marcas y horarios van en otras páginas
        from apps.vehicles.models import AgencyInfo
        context = super().get_context_data(**kwargs)
        context['agency'] = AgencyInfo.load()
        return context

class TradeInView(TemplateView):
    """Cotizá tu usado: formulario que arma el mensaje de WhatsApp con los datos del auto."""
    template_name = 'core/tradein.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Para elegir por qué unidad lo quiere cambiar (opcional); ?unidad=<id> la deja elegida
        context['stock'] = (Vehicle.objects.filter(status='AVAILABLE').select_related('brand')
                            .order_by('brand__name', 'model_name'))
        selected = self.request.GET.get('unidad', '')
        context['selected_unit'] = int(selected) if selected.isdigit() else None
        return context


class ContactView(TemplateView):
    template_name = 'core/contact.html'

    def get_context_data(self, **kwargs):
        from apps.inquiries.forms import TOPIC_CHOICES
        from .hours import schedule_groups, schedule_rows
        context = super().get_context_data(**kwargs)
        rows = schedule_rows()
        context['schedule'] = rows
        context['schedule_groups'] = schedule_groups(rows)
        # Para el aviso "Abierto ahora": tramos de lunes a domingo, en la hora de Córdoba (main.js)
        context['schedule_data'] = [[list(span) for span in row['spans']] for row in rows]
        context['topics'] = TOPIC_CHOICES
        return context


def robots_txt(request):
    if getattr(settings, 'DEMO_MODE', False):
        body = "User-agent: *\nDisallow: /\n"
    else:
        body = ("User-agent: *\nDisallow: /admin/\nDisallow: /consultas/\n"
                f"Sitemap: {request.build_absolute_uri('/sitemap.xml')}\n")
    return HttpResponse(body, content_type='text/plain')
