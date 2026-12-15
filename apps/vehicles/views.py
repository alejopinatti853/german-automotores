from django.views.generic import DetailView, TemplateView
from django.http import QueryDict
from apps.core.utils import absolute_image_url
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
        context['total_results'] = self.filterset.qs.count() if hasattr(self, 'filterset') else 0
        context['active_filters'] = self._active_filters()
        return context

    def _active_filters(self):
        """Chips de filtros activos, cada uno con la URL que lo quita."""
        params = self.request.GET
        choice_labels = {
            'fuel_type': dict(Vehicle.FuelType.choices),
            'transmission': dict(Vehicle.Transmission.choices),
            'body_type': dict(Vehicle.BodyType.choices),
            'condition': dict(Vehicle.Condition.choices),
        }
        chips = []
        for key in ['search', 'brand', 'condition', 'body_type', 'min_year', 'max_year',
                    'fuel_type', 'transmission', 'max_price']:
            value = params.get(key, '').strip()
            if not value:
                continue
            if key == 'brand':
                brand = Brand.objects.filter(pk=value).first() if value.isdigit() else None
                if not brand:
                    continue
                label = brand.name
            elif key in choice_labels:
                label = choice_labels[key].get(value)
                if not label:
                    continue
            elif key == 'search':
                label = f'“{value}”'
            elif key == 'min_year':
                label = f'Desde {value}'
            elif key == 'max_year':
                label = f'Hasta {value}'
            else:  # max_price
                try:
                    label = 'Hasta $ ' + f'{int(float(value)):,}'.replace(',', '.')
                except ValueError:
                    continue
            rest = params.copy()
            rest.pop(key, None)
            rest.pop('page', None)
            query = rest.urlencode()
            chips.append({'label': label, 'remove_url': '?' + query if query else self.request.path})
        return chips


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
        vehicle = self.object
        context['og_image'] = absolute_image_url(self.request, vehicle.cover_image)
        context['similar_vehicles'] = (
            Vehicle.objects.filter(status='AVAILABLE')
            .filter(brand=vehicle.brand)
            .exclude(pk=vehicle.pk)
            .select_related('brand')
            .prefetch_related('images')[:4]
        )
        return context


class VehicleCompareView(TemplateView):
    """Compara hasta 3 unidades lado a lado (?ids=1,2,3)."""
    template_name = 'vehicles/compare.html'
    MAX = 3

    def get_ids(self):
        ids = []
        for part in self.request.GET.get('ids', '').split(','):
            part = part.strip()
            if part.isdigit() and int(part) not in ids:
                ids.append(int(part))
        return ids[:self.MAX]

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        ids = self.get_ids()
        found = {
            v.pk: v for v in Vehicle.objects.filter(pk__in=ids)
            .select_related('brand').prefetch_related('images')
        }
        vehicles = [found[i] for i in ids if i in found]

        def best(values, pick):
            # Solo se marca si hay diferencias entre las unidades
            if len(vehicles) < 2 or len(set(values)) < 2:
                return None
            return pick(values)

        best_price = best([v.price for v in vehicles], min)
        best_km = best([v.mileage for v in vehicles], min)
        best_year = best([v.year for v in vehicles], max)
        rows = [
            ('Precio contado', [(f'$ {v.formatted_price}', v.price == best_price) for v in vehicles]),
            ('Anticipo desde', [(f'$ {v.formatted_min_down_payment}', False) for v in vehicles]),
            ('Año', [(v.year, v.year == best_year) for v in vehicles]),
            ('Kilometraje', [(f'{v.formatted_km} km', v.mileage == best_km) for v in vehicles]),
            ('Motor', [(v.engine or '—', False) for v in vehicles]),
            ('Caja', [(v.get_transmission_display(), False) for v in vehicles]),
            ('Combustible', [(v.get_fuel_type_display(), False) for v in vehicles]),
            ('Tracción', [(v.get_traction_display() or '—', False) for v in vehicles]),
            ('Carrocería', [(v.get_body_type_display(), False) for v in vehicles]),
            ('Puertas', [(v.doors, False) for v in vehicles]),
            ('Color', [(v.color or '—', False) for v in vehicles]),
            ('Condición', [(v.get_condition_display(), False) for v in vehicles]),
        ]
        context.update({
            'vehicles': vehicles,
            'rows': rows,
            'equipment': any(v.safety_list or v.comfort_list for v in vehicles),
            'remove_urls': [
                '?ids=' + ','.join(str(o.pk) for o in vehicles if o.pk != v.pk) for v in vehicles
            ],
            'compare_ids': ','.join(str(v.pk) for v in vehicles),
        })
        context['columns'] = list(zip(vehicles, context['remove_urls']))
        return context
