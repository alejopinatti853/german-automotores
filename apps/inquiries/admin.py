from django.contrib import admin
from .models import Inquiry, WhatsAppClick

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


@admin.register(WhatsAppClick)
class WhatsAppClickAdmin(admin.ModelAdmin):
    list_display = ['vehicle', 'created_at']
    list_filter = ['created_at']
    search_fields = ['vehicle__title']
    date_hierarchy = 'created_at'
    readonly_fields = ['vehicle', 'user_agent', 'created_at']

    def has_add_permission(self, request):
        return False
