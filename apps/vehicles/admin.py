from django import forms
from django.contrib import admin, messages
from django.db.models import Count, Max
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.html import format_html

from .models import Brand, FinancingTerms, Vehicle, VehicleImage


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
                  'Se achican solas antes de subir. La primera queda de portada si el auto no tiene una.',
    )

    class Meta:
        model = Vehicle
        exclude = ['slug']
        labels = {
            'model_name': 'Modelo',
            'version': 'Versión',
            'mileage': 'Kilómetros',
            'price': 'Precio contado ($)',
            'is_featured': 'Mostrar en la portada',
            'short_description': 'Frase corta (opcional)',
            'description': 'Descripción (opcional)',
        }
        help_texts = {
            'version': 'Ej: 2.8 TDI SRV 4x4 AT',
            'price': 'Sin puntos ni signos. Ej: 26500000',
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


class VehicleImageInline(admin.TabularInline):
    model = VehicleImage
    extra = 0
    fields = ['preview', 'caption', 'is_cover', 'order']
    readonly_fields = ['preview']
    verbose_name = 'foto'
    verbose_name_plural = 'Fotos cargadas'
    classes = ['ga-photos-inline']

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
    vehicle_count.short_description = 'Autos cargados'
    vehicle_count.admin_order_field = '_count'


# ---------------------------------------------------------------------------
# Autos
# ---------------------------------------------------------------------------

@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    form = VehicleAdminForm
    inlines = [VehicleImageInline]
    save_on_top = True
    list_per_page = 25
    list_display = ['thumbnail', 'vehicle_name', 'price_display', 'status', 'is_featured',
                    'whatsapp_clicks_count', 'site_link']
    list_display_links = ['thumbnail', 'vehicle_name']
    list_editable = ['status', 'is_featured']
    list_filter = ['status', 'condition', 'is_featured', 'brand']
    search_fields = ['title', 'model_name', 'version', 'brand__name']
    search_help_text = 'Buscá por marca, modelo o versión.'
    autocomplete_fields = ['brand']
    actions = ['mark_available', 'mark_reserved', 'mark_sold', 'feature', 'unfeature']

    fieldsets = (
        ('Datos principales', {
            'fields': (
                ('brand', 'model_name', 'version'),
                ('year', 'mileage'),
                ('price', 'condition'),
                ('status', 'is_featured'),
            ),
        }),
        ('Fotos', {
            'fields': ('new_photos',),
            'description': 'Las fotos ya cargadas aparecen más abajo, donde podés elegir la portada, '
                           'cambiar el orden o borrarlas.',
        }),
        ('Ficha técnica', {
            'fields': (
                ('engine', 'fuel_type'),
                ('transmission', 'traction'),
                ('body_type', 'doors', 'color'),
            ),
        }),
        ('Equipamiento', {
            'fields': (('safety_equipment', 'comfort_equipment'),),
        }),
        ('Textos de la publicación (opcional)', {
            'fields': ('title', 'short_description', 'description'),
            'classes': ('collapse',),
        }),
    )

    class Media:
        js = ('js/admin_vehicle.js',)

    def changelist_view(self, request, extra_context=None):
        return super().changelist_view(request, {'title': 'Autos', **(extra_context or {})})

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
                .select_related('brand').prefetch_related('images')
                .annotate(_whatsapp_clicks=Count('whatsapp_clicks', distinct=True)))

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
        return format_html('<strong>{}</strong><br><span class="ga-muted">{} · {} km · {}</span>',
                           obj.title, obj.year, obj.formatted_km, obj.get_condition_display())
    vehicle_name.short_description = 'Auto'
    vehicle_name.admin_order_field = 'title'

    def price_display(self, obj):
        return format_html('<span class="ga-nowrap">$ {}</span>', obj.formatted_price)
    price_display.short_description = 'Precio'
    price_display.admin_order_field = 'price'

    def whatsapp_clicks_count(self, obj):
        return obj._whatsapp_clicks
    whatsapp_clicks_count.short_description = 'Clics WhatsApp'
    whatsapp_clicks_count.admin_order_field = '_whatsapp_clicks'

    def site_link(self, obj):
        if obj.status == 'SOLD':
            return '—'
        return format_html('<a href="{}" target="_blank" rel="noopener">Ver ↗</a>', obj.get_absolute_url())
    site_link.short_description = 'En la página'

    # --- Acciones -----------------------------------------------------------

    def _set(self, request, queryset, msg, **values):
        n = queryset.update(**values)
        self.message_user(request, f'{n} auto{"s" if n != 1 else ""} {msg}.', messages.SUCCESS)

    @admin.action(description='Marcar como disponible')
    def mark_available(self, request, queryset):
        self._set(request, queryset, 'marcados como disponibles', status='AVAILABLE')

    @admin.action(description='Marcar como reservado')
    def mark_reserved(self, request, queryset):
        self._set(request, queryset, 'marcados como reservados', status='RESERVED')

    @admin.action(description='Marcar como vendido (sale del catálogo)')
    def mark_sold(self, request, queryset):
        self._set(request, queryset, 'marcados como vendidos', status='SOLD', is_featured=False)

    @admin.action(description='Mostrar en la portada')
    def feature(self, request, queryset):
        self._set(request, queryset, 'ahora en la portada', is_featured=True)

    @admin.action(description='Sacar de la portada')
    def unfeature(self, request, queryset):
        self._set(request, queryset, 'fuera de la portada', is_featured=False)


# ---------------------------------------------------------------------------
# Financiacion (registro unico: se abre directo el formulario)
# ---------------------------------------------------------------------------

@admin.register(FinancingTerms)
class FinancingTermsAdmin(admin.ModelAdmin):
    fieldsets = (
        (None, {
            'fields': ('min_down_pct', 'annual_rate_pct', 'installment_options', 'disclaimer', 'example'),
            'description': 'Estos valores se usan en las tarjetas ("Anticipo desde"), en la home y en la '
                           'calculadora de cuotas de cada auto.',
        }),
    )
    readonly_fields = ['example']

    def changelist_view(self, request, extra_context=None):
        obj, _ = FinancingTerms.objects.get_or_create(pk=1)  # sin cache: siempre el registro real
        return redirect(reverse('admin:vehicles_financingterms_change', args=[obj.pk]))

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def response_change(self, request, obj):
        self.message_user(request, 'Condiciones guardadas. Ya se ven en la página.', messages.SUCCESS)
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
