from django.views.generic import DetailView
from django_filters.views import FilterView
from .models import Vehicle, Brand
from .filters import VehicleFilter

class VehicleListView(FilterView):
    model = Vehicle
    template_name = 'vehicles/catalog.html'
    context_object_name = 'vehicles'
    filterset_class = VehicleFilter
    paginate_by = 12

    def get_queryset(self):
        # Excluir vendidos por defecto del catalogo principal o mostrarlos al final
        queryset = (
            Vehicle.objects.filter(status__in=['AVAILABLE', 'RESERVED'])
            .select_related('brand')
            .prefetch_related('images')
        )
        # Ordenamiento opcional
        order = self.request.GET.get('order', '-created_at')
        valid_orders = {
            'price_asc': 'price',
            'price_desc': '-price',
            'year_desc': '-year',
            'km_asc': 'mileage',
            '-created_at': '-created_at',
        }
        order_field = valid_orders.get(order, '-created_at')
        return queryset.order_by(order_field)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['brands'] = Brand.objects.all().order_by('name')
        context['current_order'] = self.request.GET.get('order', '-created_at')
        context['total_results'] = self.get_filterset(self.get_filterset_class()).qs.count()
        return context


class VehicleDetailView(DetailView):
    model = Vehicle
    template_name = 'vehicles/detail.html'
    context_object_name = 'vehicle'
    slug_field = 'slug'
    slug_url_kwarg = 'slug'

    def get_queryset(self):
        return Vehicle.objects.select_related('brand').prefetch_related('images')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Vehiculos similares (misma marca o misma carroceria, excluyendo el actual)
        vehicle = self.get_object()
        context['similar_vehicles'] = (
            Vehicle.objects.filter(status='AVAILABLE')
            .filter(brand=vehicle.brand)
            .exclude(pk=vehicle.pk)
            .select_related('brand')
            .prefetch_related('images')[:4]
        )
        return context
