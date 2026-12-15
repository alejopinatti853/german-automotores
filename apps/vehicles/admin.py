from django.contrib import admin
from django.db.models import Count
from django.utils.html import format_html
from .models import Brand, FinancingTerms, Vehicle, VehicleImage

class VehicleImageInline(admin.TabularInline):
    model = VehicleImage
    extra = 3
    fields = ['image', 'external_url', 'caption', 'is_cover', 'order', 'preview']
    readonly_fields = ['preview']

    def preview(self, instance):
        if instance.pk and instance.best_url:
            return format_html(
                '<img src="{}" style="width: 80px; height: 50px; object-fit: cover; border-radius: 4px;" />',
                instance.best_url
            )
        return "Sin imagen"
    preview.short_description = 'Vista previa'


@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug', 'vehicle_count']
    search_fields = ['name']
    prepopulated_fields = {'slug': ('name',)}

    def vehicle_count(self, obj):
        return obj.vehicles.count()
    vehicle_count.short_description = 'Vehículos en stock'


@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    list_display = [
        'thumbnail',
        'title',
        'brand',
        'year',
        'mileage_display',
        'price_display',
        'status',
        'is_featured',
        'whatsapp_clicks_count',
        'created_at',
    ]
    list_filter = ['brand', 'condition', 'status', 'is_featured', 'fuel_type', 'transmission', 'body_type', 'year']
    list_editable = ['status', 'is_featured']
    search_fields = ['title', 'model_name', 'version', 'brand__name', 'description']
    prepopulated_fields = {'slug': ('title',)}
    inlines = [VehicleImageInline]
    date_hierarchy = 'created_at'

    fieldsets = (
        ('Identificación del Vehículo', {
            'fields': ('title', 'slug', 'brand', 'model_name', 'version')
        }),
        ('Especificaciones Técnicas', {
            'fields': (
                ('year', 'mileage'),
                ('engine', 'fuel_type'),
                ('traction',),
                ('transmission', 'body_type'),
                ('color', 'doors'),
            )
        }),
        ('Comercialización y Precios', {
            'fields': (
                ('price', 'condition'),
                ('status', 'is_featured'),
            )
        }),
        ('Equipamiento', {
            'fields': ('safety_equipment', 'comfort_equipment'),
        }),
        ('Descripciones', {
            'fields': ('short_description', 'description'),
            'classes': ('collapse',)
        }),
    )

    def thumbnail(self, obj):
        cover = obj.cover_image
        if cover and cover.best_url:
            return format_html(
                '<img src="{}" style="width: 60px; height: 40px; object-fit: cover; border-radius: 4px;" />',
                cover.best_url
            )
        return format_html('<span style="color: #999;">Sin foto</span>')
    thumbnail.short_description = 'Foto'

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(
            _whatsapp_clicks=Count('whatsapp_clicks', distinct=True)
        )

    def whatsapp_clicks_count(self, obj):
        return obj._whatsapp_clicks
    whatsapp_clicks_count.short_description = 'Clics WhatsApp'
    whatsapp_clicks_count.admin_order_field = '_whatsapp_clicks'

    def mileage_display(self, obj):
        return f"{obj.formatted_km} km"
    mileage_display.short_description = 'Kilometraje'
    mileage_display.admin_order_field = 'mileage'

    def price_display(self, obj):
        return f"$ {obj.formatted_price}"
    price_display.short_description = 'Precio ARS'
    price_display.admin_order_field = 'price'


@admin.register(FinancingTerms)
class FinancingTermsAdmin(admin.ModelAdmin):
    list_display = ['__str__', 'updated_at']

    def has_add_permission(self, request):
        return not FinancingTerms.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False
