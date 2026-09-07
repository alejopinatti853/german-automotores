from django.contrib import admin
from .models import Inquiry

@admin.register(Inquiry)
class InquiryAdmin(admin.ModelAdmin):
    list_display = ['full_name', 'phone', 'vehicle', 'source', 'is_contacted', 'created_at']
    list_filter = ['is_contacted', 'source', 'created_at']
    list_editable = ['is_contacted']
    search_fields = ['full_name', 'phone', 'email', 'message', 'vehicle__title']
    readonly_fields = ['created_at']
    date_hierarchy = 'created_at'

    fieldsets = (
        ('Datos del Cliente', {
            'fields': ('full_name', 'phone', 'email')
        }),
        ('Detalle de la Consulta', {
            'fields': ('vehicle', 'message', 'source', 'created_at')
        }),
        ('Gestión y Seguimiento Comercial', {
            'fields': ('is_contacted', 'notes')
        }),
    )
