from django.views.generic import TemplateView
from apps.vehicles.models import Vehicle, Brand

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
            .order_by('-created_at')[:6]
        )
        # Marcas disponibles con stock
        context['brands'] = Brand.objects.all().order_by('name')
        # Total de autos en stock
        context['total_stock'] = Vehicle.objects.filter(status='AVAILABLE').count()
        return context

class AboutView(TemplateView):
    template_name = 'core/about.html'

class ContactView(TemplateView):
    template_name = 'core/contact.html'
