import django_filters
from django.db.models import Q
from .models import Vehicle, Brand

class VehicleFilter(django_filters.FilterSet):
    search = django_filters.CharFilter(method='filter_search', label='Buscar...')
    brand = django_filters.ModelChoiceFilter(queryset=Brand.objects.all(), empty_label="Todas las marcas")
    fuel_type = django_filters.ChoiceFilter(choices=Vehicle.FuelType.choices, empty_label="Cualquier combustible")
    transmission = django_filters.ChoiceFilter(choices=Vehicle.Transmission.choices, empty_label="Cualquier caja")
    body_type = django_filters.ChoiceFilter(choices=Vehicle.BodyType.choices, empty_label="Cualquier tipo")
    kind = django_filters.ChoiceFilter(choices=[('AUTO', 'Autos'), ('MOTO', 'Motos')], method='filter_kind')
    condition = django_filters.ChoiceFilter(choices=Vehicle.Condition.choices, empty_label="0 km y usados")
    min_year = django_filters.NumberFilter(field_name='year', lookup_expr='gte', label='Año desde')
    max_year = django_filters.NumberFilter(field_name='year', lookup_expr='lte', label='Año hasta')
    # price_ars: precio en pesos (los autos en dólares, convertidos con el dólar de referencia)
    min_price = django_filters.NumberFilter(field_name='price_ars', lookup_expr='gte', label='Precio mín.')
    max_price = django_filters.NumberFilter(field_name='price_ars', lookup_expr='lte', label='Precio máx.')
    max_mileage = django_filters.NumberFilter(field_name='mileage', lookup_expr='lte', label='Máx. KM')

    class Meta:
        model = Vehicle
        fields = ['brand', 'fuel_type', 'transmission', 'body_type', 'condition']

    def filter_kind(self, queryset, name, value):
        if value == 'MOTO':
            return queryset.filter(body_type__in=Vehicle.MOTO_TYPES)
        if value == 'AUTO':
            return queryset.exclude(body_type__in=Vehicle.MOTO_TYPES)
        return queryset

    def filter_search(self, queryset, name, value):
        if not value:
            return queryset
        return queryset.filter(
            Q(title__icontains=value) |
            Q(model_name__icontains=value) |
            Q(version__icontains=value) |
            Q(brand__name__icontains=value) |
            Q(short_description__icontains=value)
        )
