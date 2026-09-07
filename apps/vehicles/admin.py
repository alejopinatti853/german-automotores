from django.contrib import admin
from django.utils.html import format_html
from .models import Brand, Vehicle, VehicleImage

class VehicleImageInline(admin.TabularInline):
    model = VehicleImage
    extra = 3
    fields = ['image', 'caption', 'is_cover', 'order', 'preview']
    readonly_fields = ['preview']

    def preview(self, instance):
        if instance.image:
            return format_html(
                '<img src="{}" style="width: 80px; height: 50px; object-fit: cover; border-radius: 4px;" />',
                instance.image.url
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
        'created_at',
    ]
    list_filter = ['brand', 'status', 'is_featured', 'fuel_type', 'transmission', 'body_type', 'year']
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
                ('transmission', 'body_type'),
                ('color', 'doors'),
            )
        }),
        ('Comercialización y Precios', {
            'fields': (
                ('price', 'status', 'is_featured'),
            )
        }),
        ('Descripciones', {
            'fields': ('short_description', 'description'),
            'classes': ('collapse',)
        }),
    )

    def thumbnail(self, obj):
        cover = obj.cover_image
        if cover and cover.image:
            return format_html(
                '<img src="{}" style="width: 60px; height: 40px; object-fit: cover; border-radius: 4px;" />',
                cover.image.url
            )
        return format_html('<span style="color: #999;">Sin foto</span>')
    thumbnail.short_description = 'Foto'

    def mileage_display(self, obj):
        return f"{obj.formatted_km} km"
    mileage_display.short_description = 'Kilometraje'
    mileage_display.admin_order_field = 'mileage'

    def price_display(self, obj):
        return f"$ {obj.formatted_price}"
    price_display.short_description = 'Precio ARS'
    price_display.admin_order_field = 'price'
