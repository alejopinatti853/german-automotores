import urllib.request

from django import forms
from django.contrib import admin, messages
from django.db import models
from django.db.models import Count, Max, Q
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect
from django.template.response import TemplateResponse
from django.urls import path
from django.urls import reverse
from django.utils.html import format_html

from .models import AgencyInfo, Brand, FinancingTerms, Vehicle, VehicleImage


# ---------------------------------------------------------------------------
# Subida de varias fotos a la vez
# ---------------------------------------------------------------------------

class MultipleImageInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleImageField(forms.ImageField):
    widget = MultipleImageInput

    def clean(self, data, initial=None):
        single = super().clean
        if isinstance(data, (list, tuple)):
            return [single(item, initial) for item in data if item]
        return [single(data, initial)] if data else []


class VehicleAdminForm(forms.ModelForm):
    new_photos = MultipleImageField(
        label='Agregar fotos', required=False,
        widget=MultipleImageInput(attrs={'accept': 'image/*', 'multiple': True, 'data-ga-photos': ''}),
        help_text='Podés elegir varias a la vez (hasta 8 por guardado). '
                  'Se achican solas antes de subir. La primera queda de portada si la unidad no tiene una.',
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Tipo agrupado: autos arriba, motos abajo (elegir una moto oculta caja, tracción y puertas)
        choices = list(Vehicle.BodyType.choices)
        self.fields['body_type'].choices = [
            ('Autos', [c for c in choices if c[0] not in Vehicle.MOTO_TYPES]),
            ('Motos', [c for c in choices if c[0] in Vehicle.MOTO_TYPES]),
        ]
        self.fields['body_type'].widget.attrs['data-ga-kind'] = ','.join(Vehicle.MOTO_TYPES)

    class Meta:
        model = Vehicle
        exclude = ['slug']
        labels = {
            'model_name': 'Modelo',
            'version': 'Versión',
            'mileage': 'Kilómetros',
            'price': 'Precio contado',
            'is_featured': 'Mostrar en la portada',
            'short_description': 'Frase corta (opcional)',
            'description': 'Descripción (opcional)',
        }
        help_texts = {
            'version': 'Ej: 2.8 TDI SRV 4x4 AT',
            'price': 'Sin puntos ni signos. Ej: 26500000 en pesos o 24500 en dólares.',
            'status': 'Reservado y Vendido se muestran con etiqueta. Vendido sale del catálogo.',
            'safety_equipment': 'Un ítem por renglón. Ej: 6 airbags',
            'comfort_equipment': 'Un ítem por renglón. Ej: Climatizador bizona',
        }
        widgets = {
            'price': forms.NumberInput(attrs={'step': '1', 'min': '0', 'data-ga-money': ''}),
            'mileage': forms.NumberInput(attrs={'step': '1', 'min': '0', 'data-ga-money': ''}),
            'safety_equipment': forms.Textarea(attrs={'rows': 6, 'placeholder': '6 airbags\nControl de estabilidad\nCámara de retroceso'}),
            'comfort_equipment': forms.Textarea(attrs={'rows': 6, 'placeholder': 'Climatizador automático\nApple CarPlay / Android Auto\nTapizado de cuero'}),
            'description': forms.Textarea(attrs={'rows': 5}),
        }


def _is_public_http_url(url):
    """Solo http/https hacia direcciones públicas: el servidor no debe pedir nada de su red interna."""
    import ipaddress
    import socket
    from urllib.parse import urlsplit
    parts = urlsplit(url)
    if parts.scheme not in ('http', 'https') or not parts.hostname:
        return False
    try:
        infos = socket.getaddrinfo(parts.hostname, parts.port or (443 if parts.scheme == 'https' else 80))
    except OSError:
        return False
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast or ip.is_unspecified:
            return False
    return True


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """No seguir redirecciones (podrían apuntar a una dirección interna)."""
    def redirect_request(self, *args, **kwargs):
        return None


class VehicleImageInline(admin.TabularInline):
    """Fotos ya cargadas, en grilla. Las nuevas se suben con "Agregar fotos"."""
    model = VehicleImage
    extra = 0
    fields = ['preview', 'caption', 'credit', 'credit_url', 'is_cover', 'order']
    readonly_fields = ['preview']
    verbose_name = 'foto'
    verbose_name_plural = 'Fotos cargadas'
    classes = ['ga-photos-inline']
    formfield_overrides = {
        models.CharField: {'widget': forms.TextInput(attrs={'placeholder': 'Leyenda (opcional)'})},
    }

    def has_add_permission(self, request, obj=None):
        return False  # se agregan desde "Agregar fotos", varias a la vez

    def preview(self, instance):
        if instance.pk and instance.best_url:
            return format_html('<a href="{0}" target="_blank" rel="noopener"><img src="{0}" class="ga-thumb-lg" alt=""></a>',
                               instance.best_url)
        return '—'
    preview.short_description = 'Foto'


# ---------------------------------------------------------------------------
# Marcas
# ---------------------------------------------------------------------------

@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    list_display = ['name', 'vehicle_count']
    search_fields = ['name']
    fields = ['name', 'logo']

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_count=Count('vehicles'))

    def vehicle_count(self, obj):
        return obj._count
    vehicle_count.short_description = 'Unidades cargadas'
    vehicle_count.admin_order_field = '_count'


# ---------------------------------------------------------------------------
# Autos
# ---------------------------------------------------------------------------

class FichaFilter(admin.SimpleListFilter):
    title = 'ficha'
    parameter_name = 'ficha'

    def lookups(self, request, model_admin):
        return [('incompleta', 'Ficha incompleta')]

    def queryset(self, request, queryset):
        if self.value() == 'incompleta':
            return queryset.exclude(status='SOLD').filter(Vehicle.incomplete_q())
        return queryset


def _agency_whatsapp():
    """Número de la agencia con espacios, para leerlo: +54 9 358 415-6833."""
    import re
    from django.conf import settings
    return '+' + re.sub(r'^(\d{2})(\d)(\d{3})(\d{3})(\d+)$', r'\1 \2 \3 \4-\5', settings.DEALERSHIP_WHATSAPP)


STATUS_TABS = [('', 'Todos'), ('AVAILABLE', 'Disponibles'), ('RESERVED', 'Reservados'), ('SOLD', 'Vendidos')]


@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    form = VehicleAdminForm
    inlines = [VehicleImageInline]
    list_per_page = 30
    ordering = ['-created_at']  # los últimos cargados primero
    list_display = ['thumbnail', 'vehicle_name', 'price_display', 'status', 'is_featured', 'visits', 'site_link']
    list_display_links = ['thumbnail', 'vehicle_name']
    list_editable = ['status', 'is_featured']
    list_filter = ['status', FichaFilter]  # se muestran como pestañas arriba, sin panel lateral
    search_fields = ['title', 'model_name', 'version', 'brand__name']
    search_help_text = None
    autocomplete_fields = ['brand']
    actions = None  # el estado y la portada se cambian directo en la lista
    change_list_template = 'admin/ga_change_list.html'

    fieldsets = (
        ('Datos principales', {
            'description': 'Con estos datos y una foto la unidad ya aparece en la página. Lo de abajo lo podés completar después.',
            'fields': (
                ('brand', 'model_name', 'version'),
                ('body_type', 'condition'),
                ('year', 'mileage'),
                ('price', 'currency'),
                ('status', 'is_featured'),
                ('highlight',),
            ),
        }),
        ('Fotos', {
            'fields': ('new_photos',),
            'classes': ('ga-photos-fieldset',),
        }),
        ('Ficha técnica', {
            'description': 'Se muestra en la ficha del auto. Si falta el motor o la tracción, el inicio del panel te lo avisa.',
            'fields': (
                ('engine', 'displacement', 'fuel_type'),
                ('transmission', 'traction'),
                ('doors', 'color'),
            ),
        }),
        ('Equipamiento', {
            'fields': (('safety_equipment', 'comfort_equipment'),),
        }),
        ('Textos (opcional)', {
            'fields': ('title', 'short_description', 'description'),
            'classes': ('collapse',),
        }),
    )

    class Media:
        js = ('js/admin_vehicle.js',)

    def changelist_view(self, request, extra_context=None):
        counts = dict(Vehicle.objects.values_list('status').annotate(n=Count('id')).order_by())
        current = request.GET.get('status__exact', '')
        tabs = [{
            'label': label,
            'url': f'?status__exact={value}' if value else '?',
            'count': counts.get(value, 0) if value else sum(counts.values()),
            'active': value == current,
        } for value, label in STATUS_TABS]
        return super().changelist_view(request, {'title': 'Autos y motos', 'status_tabs': tabs, 'ga_add_label': '+ Cargar unidad', **(extra_context or {})})

    def changeform_view(self, request, object_id=None, form_url='', extra_context=None):
        context = {
            'show_save_and_add_another': False,
            'title': 'Editar unidad' if object_id else 'Cargar unidad',
            **(extra_context or {}),
        }
        return super().changeform_view(request, object_id, form_url, context)

    def response_add(self, request, obj, post_url_continue=None):
        response = super().response_add(request, obj, post_url_continue)
        if '_popup' not in request.POST and obj.status != 'SOLD':
            self.message_user(request, format_html(
                'Si querés, ya podés <a href="{}">armar la publicación para Instagram y Facebook</a>.',
                reverse('admin:vehicles_vehicle_story', args=[obj.pk])), messages.INFO)
        return response

    # --- Publicar en redes (imagen y texto) -----------------------------------

    def get_urls(self):
        extra = [
            path('<int:pk>/redes/', self.admin_site.admin_view(self.story_view), name='vehicles_vehicle_story'),
            path('<int:pk>/redes/foto/<int:image_id>/', self.admin_site.admin_view(self.story_photo),
                 name='vehicles_vehicle_story_photo'),
            path('<int:pk>/marketplace/', self.admin_site.admin_view(self.marketplace_view),
                 name='vehicles_vehicle_marketplace'),
        ]
        return extra + super().get_urls()

    def story_view(self, request, pk):
        vehicle = get_object_or_404(Vehicle.objects.select_related('brand').prefetch_related('images'), pk=pk)
        if not self.has_view_permission(request, vehicle):
            raise Http404
        from django.conf import settings
        context = {
            **self.admin_site.each_context(request),
            'title': 'Publicar en redes',
            'subtitle': vehicle.title,
            'opts': self.model._meta,
            'vehicle': vehicle,
            'photos': sorted(vehicle.images.all(), key=lambda i: (not i.is_cover, i.order, i.pk)),
            'caption': self.caption_for(request, vehicle),
            'story_data': {
                'meta': f"{vehicle.year}{'  |  ' + vehicle.version if vehicle.version else ''}",
                'name': f'{vehicle.brand.name} {vehicle.model_name}',
                'price': f'{vehicle.price_symbol} {vehicle.formatted_price}',
                'specs': vehicle.key_specs,
                'condition': vehicle.get_condition_display(),
                'address': settings.DEALERSHIP_STREET + ', Río Cuarto',
                'whatsapp': settings.DEALERSHIP_WHATSAPP,
                'slug': vehicle.slug,
            },
        }
        return TemplateResponse(request, 'admin/vehicles/vehicle/story.html', context)

    @staticmethod
    def caption_for(request, vehicle):
        """Texto listo para pegar abajo de la foto en Instagram o Facebook."""
        from django.conf import settings
        from .models import FinancingTerms
        lines = [f'{vehicle.title} {vehicle.year}'.strip()]
        if vehicle.version and vehicle.version not in vehicle.title:
            lines[0] += f' {vehicle.version}'
        lines.append(' | '.join(vehicle.key_specs))
        lines.append('')
        lines.append(f'Precio contado: {vehicle.price_symbol} {vehicle.formatted_price}')
        terms = FinancingTerms.load()
        if terms.enabled:
            lines.append(f'Anticipo desde {vehicle.price_symbol} {vehicle.formatted_min_down_payment} y el resto en cuotas fijas.')
        if vehicle.highlight:
            lines.append(f'{vehicle.get_highlight_display()}.')
        lines.append('Tomamos tu usado.')
        lines.append('')
        lines.append(f'Consultas por WhatsApp: {_agency_whatsapp()}')
        lines.append(f'Fotos y ficha completa: {request.build_absolute_uri(vehicle.get_absolute_url())}')
        lines.append(f'{settings.DEALERSHIP_STREET}, Río Cuarto')
        lines.append('')
        tags = ['#GermanAutomotores', '#RioCuarto', '#' + ''.join(vehicle.brand.name.split()),
                '#' + ''.join(vehicle.model_name.split()), '#0km' if vehicle.condition == Vehicle.Condition.CERO_KM else '#AutosUsados']
        lines.append(' '.join(tags))
        return '\n'.join(lines)

    # --- Ayuda para Facebook Marketplace --------------------------------------
    # No publica nada: ordena los datos como los pide el formulario de Facebook para copiarlos a mano.

    MARKETPLACE_URL = 'https://www.facebook.com/marketplace/create/vehicle'
    MARKETPLACE_MAX_PHOTOS = 20

    def marketplace_view(self, request, pk):
        vehicle = get_object_or_404(Vehicle.objects.select_related('brand').prefetch_related('images'), pk=pk)
        if not self.has_view_permission(request, vehicle):
            raise Http404
        images = sorted(vehicle.images.all(), key=lambda i: (not i.is_cover, i.order, i.pk))
        # Las fotos con crédito son ilustrativas (de terceros): no muestran la unidad que se vende
        own = [i for i in images if i.best_url and not i.credit]
        context = {
            **self.admin_site.each_context(request),
            'title': 'Publicar en Marketplace',
            'subtitle': vehicle.title,
            'opts': self.model._meta,
            'vehicle': vehicle,
            'photos': own[:self.MARKETPLACE_MAX_PHOTOS],
            'max_photos': self.MARKETPLACE_MAX_PHOTOS,
            'extra_photos': len(own) > self.MARKETPLACE_MAX_PHOTOS,
            'third_party_photos': sum(1 for i in images if i.credit),
            'marketplace_url': self.MARKETPLACE_URL,
            'fields': self.marketplace_fields(vehicle),
            'description': self.marketplace_description(vehicle),
        }
        return TemplateResponse(request, 'admin/vehicles/vehicle/marketplace.html', context)

    @staticmethod
    def marketplace_fields(vehicle):
        """Datos del formulario de Facebook. Con 'to_copy' se escriben; sin 'to_copy' se eligen de una lista."""
        usd = vehicle.currency == Vehicle.Currency.USD
        price, km = str(int(vehicle.price)), str(vehicle.mileage)
        fields = [
            {'label': 'Tipo de vehículo', 'value': 'Motocicleta' if vehicle.is_moto else 'Auto o camioneta'},
            {'label': 'Año', 'value': str(vehicle.year)},
            {'label': 'Marca', 'value': vehicle.brand.name, 'to_copy': vehicle.brand.name},
            {'label': 'Modelo', 'value': vehicle.model_name, 'to_copy': vehicle.model_name},
            {'label': 'Kilometraje', 'value': f'{vehicle.formatted_km} km', 'to_copy': km},
            {'label': 'Precio', 'value': f'{vehicle.price_symbol} {vehicle.formatted_price}', 'to_copy': price,
             'note': 'Está en dólares: revisá que Facebook no lo tome como pesos.' if usd else ''},
        ]
        if not vehicle.is_moto:
            fields.append({'label': 'Carrocería', 'value': vehicle.get_body_type_display()})
        fields += [
            {'label': 'Color exterior', 'value': vehicle.color, 'missing': not vehicle.color},
            {'label': 'Combustible', 'value': vehicle.get_fuel_type_display()},
            {'label': 'Transmisión', 'value': vehicle.get_transmission_display()},
        ]
        return fields

    @staticmethod
    def marketplace_description(vehicle):
        """Descripción para Marketplace: sin links ni hashtags, y dice que vende una agencia."""
        from django.conf import settings
        lines = [f'{vehicle.title} {vehicle.year}', ' | '.join(vehicle.key_specs)]
        if vehicle.version and vehicle.version not in vehicle.title:
            lines.append(f'Versión: {vehicle.version}')
        for label, value in (('Motor', vehicle.engine), ('Tracción', vehicle.get_traction_display()), ('Color', vehicle.color)):
            if value:
                lines.append(f'{label}: {value}')
        if vehicle.highlight:
            lines.append(f'{vehicle.get_highlight_display()}.')
        text = (vehicle.description or vehicle.short_description).strip()
        if text:
            lines += ['', text]
        equipment = vehicle.safety_list + vehicle.comfort_list
        if equipment:
            lines += ['', 'Equipamiento:'] + [f'- {item}' for item in equipment]
        lines += ['', f'Precio contado: {vehicle.price_symbol} {vehicle.formatted_price}']
        if FinancingTerms.load().enabled:
            lines.append(f'Anticipo desde {vehicle.price_symbol} {vehicle.formatted_min_down_payment} y el resto en cuotas fijas.')
        lines += ['Tomamos tu usado.', '',
                  f'Vende {settings.DEALERSHIP_NAME}, agencia de Río Cuarto.',
                  f'{settings.DEALERSHIP_STREET}, Río Cuarto',
                  f'WhatsApp: {_agency_whatsapp()}']
        return '\n'.join(lines)

    def story_photo(self, request, pk, image_id):
        """Entrega la foto desde este mismo sitio, para poder dibujarla y descargarla en el navegador."""
        image = get_object_or_404(VehicleImage, pk=image_id, vehicle_id=pk)
        data, content_type = b'', 'image/jpeg'
        if image.image and image.image.name:
            with image.image.open('rb') as f:
                data = f.read()
            if image.image.name.lower().endswith('.png'):
                content_type = 'image/png'
        elif image.external_url and _is_public_http_url(image.external_url):
            req = urllib.request.Request(image.external_url, headers={'User-Agent': 'GermanAutomotores/1.0'})
            opener = urllib.request.build_opener(_NoRedirect)
            try:
                with opener.open(req, timeout=8) as resp:
                    data = resp.read(6 * 1024 * 1024)
                    content_type = resp.headers.get_content_type() or content_type
            except Exception:
                raise Http404
        if not data or not content_type.startswith('image/'):
            raise Http404
        response = HttpResponse(data, content_type=content_type)
        response['Cache-Control'] = 'private, max-age=3600'
        return response

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        brand = form.base_fields.get('brand')
        if brand is not None:
            # Solo el "+" para agregar una marca nueva; menos íconos que confundan
            brand.widget.can_change_related = False
            brand.widget.can_delete_related = False
            brand.widget.can_view_related = False
        return form

    def get_queryset(self, request):
        return (super().get_queryset(request)
                .select_related('brand').prefetch_related('images'))

    def save_model(self, request, obj, form, change):
        if obj.status == 'SOLD':
            obj.is_featured = False  # un vendido no queda en la portada
        super().save_model(request, obj, form, change)

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        vehicle = form.instance
        photos = form.cleaned_data.get('new_photos') or []
        if photos:
            start = (vehicle.images.aggregate(m=Max('order'))['m'] or 0) + 1
            has_cover = vehicle.images.filter(is_cover=True).exists()
            for i, photo in enumerate(photos):
                VehicleImage.objects.create(vehicle=vehicle, image=photo, order=start + i,
                                            is_cover=(not has_cover and i == 0))
            messages.success(request, f'Se agregaron {len(photos)} foto{"s" if len(photos) != 1 else ""}.')
        # Una sola portada
        covers = list(vehicle.images.filter(is_cover=True).order_by('order', 'id'))
        if len(covers) > 1:
            VehicleImage.objects.filter(pk__in=[c.pk for c in covers[1:]]).update(is_cover=False)

    # --- Columnas -----------------------------------------------------------

    def thumbnail(self, obj):
        cover = obj.cover_image
        if cover and cover.best_url:
            return format_html('<img src="{}" class="ga-thumb" alt="">', cover.best_url)
        return format_html('<span class="ga-thumb ga-thumb-empty">Sin foto</span>')
    thumbnail.short_description = ''

    def vehicle_name(self, obj):
        return format_html('<span class="ga-car-name">{}</span><span class="ga-muted">{} · {} km · {}</span>',
                           obj.title, obj.year, obj.formatted_km, obj.get_condition_display())
    vehicle_name.short_description = 'Unidad'
    vehicle_name.admin_order_field = 'title'

    def price_display(self, obj):
        return format_html('<span class="ga-nowrap">{} {}</span>', obj.price_symbol, obj.formatted_price)
    price_display.short_description = 'Precio'
    price_display.admin_order_field = 'price'

    def visits(self, obj):
        return format_html('<span class="ga-nowrap">{}</span>', obj.view_count)
    visits.short_description = 'Visitas'
    visits.admin_order_field = 'view_count'

    def site_link(self, obj):
        if obj.status == 'SOLD':
            return ''
        return format_html(
            '<span class="ga-row-links"><a href="{}" class="ga-btn ga-btn-small">Publicar en redes</a>'
            '<a href="{}" target="_blank" rel="noopener" class="ga-muted-link">Ver en la página ↗</a></span>',
            reverse('admin:vehicles_vehicle_story', args=[obj.pk]), obj.get_absolute_url())
    site_link.short_description = ''


# ---------------------------------------------------------------------------
# Financiacion (registro unico: se abre directo el formulario)
# ---------------------------------------------------------------------------

@admin.register(FinancingTerms)
class FinancingTermsAdmin(admin.ModelAdmin):
    fieldsets = (
        (None, {
            'fields': ('enabled',),
        }),
        ('Condiciones', {
            'fields': ('min_down_pct', 'annual_rate_pct', 'installment_options', 'disclaimer', 'example'),
            'description': 'Con la financiación activada, estos valores se ven en las tarjetas ("Anticipo desde"), '
                           'en el inicio y en la ficha de cada auto.',
        }),
        ('Autos en dólares', {
            'fields': ('usd_rate',),
        }),
    )
    readonly_fields = ['example']

    def changeform_view(self, request, object_id=None, form_url='', extra_context=None):
        context = {'title': 'Financiación', 'subtitle': None, 'show_save_and_add_another': False,
                   'show_save_and_continue': False, **(extra_context or {})}
        return super().changeform_view(request, object_id, form_url, context)

    def changelist_view(self, request, extra_context=None):
        obj, _ = FinancingTerms.objects.get_or_create(pk=1)  # sin cache: siempre el registro real
        return redirect(reverse('admin:vehicles_financingterms_change', args=[obj.pk]))

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def response_change(self, request, obj):
        if obj.enabled:
            text = 'Condiciones guardadas. Ya se ven en la página.'
        else:
            text = 'Guardado. El anticipo y las cuotas quedaron ocultos en la página.'
        self.message_user(request, text, messages.SUCCESS)
        return redirect(reverse('admin:vehicles_financingterms_change', args=[obj.pk]))

    def example(self, obj):
        price = 20_000_000
        down = price * obj.min_down_pct / 100
        balance = price - down
        n = obj.max_installments
        rate = float(obj.annual_rate_pct) / 100 / 12
        cuota = balance * rate / (1 - (1 + rate) ** -n) if rate else balance / n
        fmt = lambda v: f'$ {int(round(v)):,}'.replace(',', '.')
        return format_html(
            'Para un auto de <strong>{}</strong>: anticipo de <strong>{}</strong> y '
            '<strong>{} cuotas de {}</strong> (aprox.).', fmt(price), fmt(down), n, fmt(cuota))
    example.short_description = 'Ejemplo con estos valores'


# ---------------------------------------------------------------------------
# La agencia (registro unico: se abre directo el formulario)
# ---------------------------------------------------------------------------

@admin.register(AgencyInfo)
class AgencyInfoAdmin(admin.ModelAdmin):
    fields = ('about_text',)
    formfield_overrides = {models.TextField: {'widget': forms.Textarea(attrs={'rows': 8, 'style': 'width:100%'})}}

    def changeform_view(self, request, object_id=None, form_url='', extra_context=None):
        context = {'title': 'La agencia', 'subtitle': None, 'show_save_and_add_another': False,
                   'show_save_and_continue': False, **(extra_context or {})}
        return super().changeform_view(request, object_id, form_url, context)

    def changelist_view(self, request, extra_context=None):
        obj = AgencyInfo.load()
        return redirect(reverse('admin:vehicles_agencyinfo_change', args=[obj.pk]))

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def response_change(self, request, obj):
        self.message_user(request, 'Texto guardado. Ya se ve en la página Nosotros.', messages.SUCCESS)
        return redirect(reverse('admin:vehicles_agencyinfo_change', args=[obj.pk]))
