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

        # Auto protagonista: el primer destacado con foto (si no hay, el último ingreso con foto)
        candidates = list(available.order_by('-is_featured', '-created_at')[:12])
        hero = next((v for v in candidates if v.cover_image), None)
        context['hero_vehicle'] = hero
        if hero:
            context['og_image'] = absolute_image_url(self.request, hero.cover_image)

        # Grilla: destacados primero y después los últimos ingresos, sin repetir el del hero
        context['home_vehicles'] = [v for v in candidates if v != hero][:8]

        # Accesos por tipo de carrocería, solo los que hay en stock
        counts = dict(available.order_by().values_list('body_type').annotate(n=Count('id')))
        catalog_url = reverse('vehicles:catalog')
        context['body_shortcuts'] = [
            {'label': label, 'count': counts[value], 'url': f'{catalog_url}?body_type={value}'}
            for value, label in Vehicle.BodyType.choices if counts.get(value)
        ]
        context['brands'] = Brand.objects.filter(vehicles__status='AVAILABLE').distinct().order_by('name')
        context['total_stock'] = sum(counts.values())

        # Vendidos recientemente (solo con foto y si hay al menos dos: da confianza, no relleno)
        sold = [v for v in Vehicle.objects.filter(status='SOLD').select_related('brand')
                .prefetch_related('images').order_by('-updated_at')[:8] if v.cover_image][:4]
        context['recently_sold'] = sold if len(sold) >= 2 else []
        return context

class AboutView(TemplateView):
    template_name = 'core/about.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        available = Vehicle.objects.filter(status='AVAILABLE')
        # Solo datos reales que salen del stock cargado
        context['total_stock'] = available.count()
        context['brand_count'] = available.values('brand').distinct().count()
        context['body_count'] = available.values('body_type').distinct().count()
        context['photo_vehicle'] = next(
            (v for v in available.filter(is_featured=True).select_related('brand').prefetch_related('images')
             if v.cover_image), None)
        return context

class ContactView(TemplateView):
    template_name = 'core/contact.html'


def robots_txt(request):
    if getattr(settings, 'DEMO_MODE', False):
        body = "User-agent: *\nDisallow: /\n"
    else:
        body = ("User-agent: *\nDisallow: /admin/\nDisallow: /consultas/\n"
                f"Sitemap: {request.build_absolute_uri('/sitemap.xml')}\n")
    return HttpResponse(body, content_type='text/plain')
