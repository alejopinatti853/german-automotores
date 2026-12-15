from django.views.generic import TemplateView
from apps.vehicles.models import Vehicle, Brand
from .utils import absolute_image_url

class HomeView(TemplateView):
    template_name = 'core/home.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Vehiculos destacados disponibles para la portada
        context['featured_vehicles'] = (
            Vehicle.objects.filter(status='AVAILABLE', is_featured=True)
            .select_related('brand')
            .prefetch_related('images')[:6]
        )
        # Ultimos ingresos disponibles
        context['latest_vehicles'] = (
            Vehicle.objects.filter(status='AVAILABLE')
            .select_related('brand')
            .prefetch_related('images')
            .order_by('-created_at')[:4]
        )
        # Auto protagonista del hero: el primer destacado que tenga foto
        context['hero_vehicle'] = next(
            (v for v in context['featured_vehicles'] if v.cover_image), None
        )

        if context['hero_vehicle']:
            context['og_image'] = absolute_image_url(self.request, context['hero_vehicle'].cover_image)

        # Grilla de destacados sin repetir el auto del hero
        context['featured_grid'] = [
            v for v in context['featured_vehicles'] if v != context['hero_vehicle']
        ][:4]

        # Solo marcas con unidades disponibles
        context['brands'] = (
            Brand.objects.filter(vehicles__status='AVAILABLE').distinct().order_by('name')
        )
        context['body_types'] = Vehicle.BodyType.choices
        context['year_options'] = [2024, 2022, 2020, 2018, 2015, 2010]
        # Total de autos en stock
        context['total_stock'] = Vehicle.objects.filter(status='AVAILABLE').count()
        return context

class AboutView(TemplateView):
    template_name = 'core/about.html'

class ContactView(TemplateView):
    template_name = 'core/contact.html'
