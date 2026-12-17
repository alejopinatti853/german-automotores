from django.db.models import Count
from django.views.generic import DetailView
from django.http import QueryDict
from apps.core.utils import absolute_image_url
from django_filters.views import FilterView
from .models import Brand, FinancingTerms, Vehicle
from .filters import VehicleFilter

def with_price_ars(queryset):
    """Agrega el precio en pesos (los autos en dólares se pasan con el dólar de referencia)."""
    from django.db.models import Case, DecimalField, F, Value, When
    rate = FinancingTerms.load().usd_rate or 1
    return queryset.annotate(price_ars=Case(
        When(currency='USD', then=F('price') * Value(rate)),
        default=F('price'),
        output_field=DecimalField(max_digits=20, decimal_places=2),
    ))


class VehicleListView(FilterView):
    model = Vehicle
    template_name = 'vehicles/catalog.html'
    context_object_name = 'vehicles'
    filterset_class = VehicleFilter
    paginate_by = 12

    SHOWCASE_SIZE = 5

    def _showcase(self):
        """Mosaico de destacados arriba del catálogo: solo sin filtros ni orden elegido, y si hay stock para
        llenarlo. Primero los marcados "En portada", después los últimos ingresos; todos con foto."""
        if hasattr(self, '_showcase_cache'):
            return self._showcase_cache
        picked = []
        if not any(v for k, v in self.request.GET.items() if k != 'page'):
            available = (Vehicle.objects.filter(status='AVAILABLE').select_related('brand')
                         .prefetch_related('images').order_by('-is_featured', '-created_at'))
            if available.count() > self.SHOWCASE_SIZE:
                picked = [v for v in available[:20] if v.cover_image][:self.SHOWCASE_SIZE]
                if len(picked) < self.SHOWCASE_SIZE:
                    picked = []
        self._showcase_cache = picked
        return picked

    def get_queryset(self):
        queryset = self.base_queryset()
        showcase = self._showcase()
        if showcase:  # los del mosaico no se repiten en la grilla
            queryset = queryset.exclude(pk__in=[v.pk for v in showcase])
        return queryset

    def base_queryset(self):
        # Excluir vendidos por defecto del catalogo principal o mostrarlos al final
        queryset = (
            Vehicle.objects.filter(status__in=['AVAILABLE', 'RESERVED'])
            .select_related('brand')
            .prefetch_related('images')
        )
        # Ordenamiento opcional
        order = self.request.GET.get('order', '-created_at')
        queryset = with_price_ars(queryset)
        valid_orders = {
            'price_asc': 'price_ars',
            'price_desc': '-price_ars',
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
        from apps.core.views import budget_options
        context['budget_options'] = budget_options(Vehicle.objects.filter(status='AVAILABLE'))
        max_price = self.request.GET.get('max_price', '')
        if max_price.isdigit() and int(max_price) not in {o['value'] for o in context['budget_options']}:
            context['custom_max_price'] = int(max_price)
            context['custom_max_price_label'] = f"{int(max_price):,}".replace(',', '.')
        context['total_results'] = (self.filterset.qs.count() if hasattr(self, 'filterset') else 0) + len(self._showcase())
        page = context.get('page_obj')
        context['showcase'] = self._showcase() if not page or page.number == 1 else []
        context['active_filters'] = self._active_filters()
        context['body_tabs'] = self._body_tabs()
        context['page_title'] = self._page_title()
        context['in_motos'] = context['page_title'] == 'Motos en stock'
        context['condition_tabs'] = self._condition_tabs()
        context['price_ranges'] = self._price_ranges()
        context['advanced_filter_count'] = sum(
            1 for key in ['search', 'brand', 'min_year', 'max_year', 'fuel_type', 'transmission', 'min_price', 'max_price']
            if self.request.GET.get(key, '').strip()
        )
        return context

    def _url_with(self, key, value, **more):
        """URL del catálogo con parámetros cambiados (o quitados, con None) y sin página."""
        params = self.request.GET.copy()
        params.pop('page', None)
        for k, v in {key: value, **more}.items():
            params.pop(k, None)
            if v:
                params[k] = v
        query = params.urlencode()
        return '?' + query if query else self.request.path

    def _counts_without(self, key, field):
        """Cuenta unidades por `field` aplicando todos los filtros menos `key`."""
        data = self.request.GET.copy()
        data.pop(key, None)
        qs = VehicleFilter(data, queryset=self.base_queryset()).qs.order_by()
        return {row[field]: row['n'] for row in qs.values(field).annotate(n=Count('id'))}

    def _body_tabs(self):
        """Accesos rápidos por tipo, solo los que hay en stock. Las motos van juntas en "Motos";
        adentro de Motos se ven sus tipos (calle, enduro, scooter)."""
        data = self.request.GET.copy()
        data.pop('kind', None)
        data.pop('body_type', None)
        qs = VehicleFilter(data, queryset=self.base_queryset()).qs.order_by()
        counts = {row['body_type']: row['n'] for row in qs.values('body_type').annotate(n=Count('id'))}
        current = self.request.GET.get('body_type', '')
        in_motos = self.request.GET.get('kind') == 'MOTO' or current in Vehicle.MOTO_TYPES
        moto_count = sum(n for value, n in counts.items() if value in Vehicle.MOTO_TYPES)

        tabs = [{'label': 'Todos', 'value': '', 'count': sum(counts.values()),
                 'url': self._url_with('body_type', None, kind=None),
                 'active': not current and not self.request.GET.get('kind')}]
        moto_tab = {'label': 'Motos', 'value': '', 'count': moto_count,
                    'url': self._url_with('body_type', None, kind='MOTO'), 'active': in_motos and not current}
        for value, label in Vehicle.BodyType.choices:
            is_moto = value in Vehicle.MOTO_TYPES
            if is_moto != in_motos or not (counts.get(value) or current == value):
                continue
            tabs.append({'label': label, 'value': value, 'count': counts.get(value, 0),
                         'url': self._url_with('body_type', value, kind='MOTO' if is_moto else None),
                         'active': current == value})
        if moto_count or in_motos:
            tabs.insert(1 if in_motos else len(tabs), moto_tab)
        return tabs

    def _page_title(self):
        kind = self.request.GET.get('kind')
        body = self.request.GET.get('body_type', '')
        if kind == 'MOTO' or body in Vehicle.MOTO_TYPES:
            return 'Motos en stock'
        if kind == 'AUTO' or body:
            return 'Autos en stock'
        return 'Autos y motos en stock'

    def _condition_tabs(self):
        current = self.request.GET.get('condition', '')
        options = [('', 'Todos'), ('USADO', 'Usados'), ('0KM', '0 km')]
        return [{'label': label, 'url': self._url_with('condition', value), 'active': current == value}
                for value, label in options]

    NICE_MILLIONS = (3, 5, 8, 10, 12, 15, 20, 25, 30, 40, 50, 60, 75, 100, 150, 200)

    def _price_ranges(self):
        """Rangos de precio con un toque: parten el stock disponible en tercios y redondean a millones "lindos".
        Salen del stock real, así se acomodan solos cuando cambian los precios."""
        prices = sorted(float(p) for p in with_price_ars(Vehicle.objects.filter(status='AVAILABLE').order_by())
                        .values_list('price_ars', flat=True))
        if len(prices) < 6:
            return []
        def nice(value):
            return next((m for m in self.NICE_MILLIONS if m * 1_000_000 >= value), None)
        cuts = []
        for q in (len(prices) // 3, 2 * len(prices) // 3):
            m = nice(prices[q])
            if m and m not in cuts:
                cuts.append(m)
        if not cuts:
            return []
        cur_min = self.request.GET.get('min_price', '')
        cur_max = self.request.GET.get('max_price', '')
        bounds = [(None, cuts[0])] + list(zip(cuts, cuts[1:])) + [(cuts[-1], None)]
        out = []
        for low, high in bounds:
            lo = str(low * 1_000_000) if low else ''
            hi = str(high * 1_000_000) if high else ''
            if low and high:
                label = f'$ {low} a {high} M'
            elif high:
                label = f'Hasta $ {high} M'
            else:
                label = f'Más de $ {low} M'
            count = sum(1 for p in prices if (not low or p >= low * 1_000_000) and (not high or p <= high * 1_000_000))
            active = cur_min == lo and cur_max == hi
            url = self._url_with('min_price', None if active else lo, max_price=None if active else hi)
            out.append({'label': label, 'count': count, 'url': url, 'active': active})
        return out

    def _active_filters(self):
        """Chips de filtros activos, cada uno con la URL que lo quita."""
        params = self.request.GET
        choice_labels = {
            'fuel_type': dict(Vehicle.FuelType.choices),
            'transmission': dict(Vehicle.Transmission.choices),
            'body_type': dict(Vehicle.BodyType.choices),
            'condition': dict(Vehicle.Condition.choices),
            'kind': {'AUTO': 'Autos', 'MOTO': 'Motos'},
        }
        chips = []
        for key in ['search', 'brand', 'condition', 'kind', 'body_type', 'min_year', 'max_year',
                    'fuel_type', 'transmission', 'min_price', 'max_price']:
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
            else:  # min_price / max_price
                try:
                    label = ('Desde $ ' if key == 'min_price' else 'Hasta $ ') + f'{int(float(value)):,}'.replace(',', '.')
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

    def get(self, request, *args, **kwargs):
        response = super().get(request, *args, **kwargs)
        self._count_visit(request, response)
        return response

    def _count_visit(self, request, response):
        """Suma una visita: una por persona cada 6 horas, sin contar bots ni asesores."""
        from django.db.models import F
        from apps.inquiries.views import BOT_USER_AGENT_RE
        vehicle = self.object
        cookie = f'v{vehicle.pk}'
        agent = request.META.get('HTTP_USER_AGENT', '')
        if (not agent or BOT_USER_AGENT_RE.search(agent) or request.COOKIES.get(cookie)
                or getattr(request.user, 'is_staff', False)):
            return
        Vehicle.objects.filter(pk=vehicle.pk).update(view_count=F('view_count') + 1)
        response.set_cookie(cookie, '1', max_age=6 * 3600, httponly=True, samesite='Lax')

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
