from django.contrib import admin, messages
from django.utils.html import format_html

from .models import Inquiry, WhatsAppClick


class PendingFilter(admin.SimpleListFilter):
    title = 'estado'
    parameter_name = 'is_contacted__exact'

    def lookups(self, request, model_admin):
        return [('0', 'Sin responder'), ('1', 'Respondidas')]

    def queryset(self, request, queryset):
        if self.value() in ('0', '1'):
            return queryset.filter(is_contacted=self.value() == '1')
        return queryset


@admin.register(Inquiry)
class InquiryAdmin(admin.ModelAdmin):
    list_display = ['state', 'full_name', 'phone', 'vehicle_link', 'short_message', 'created_at', 'reply_button']
    list_display_links = ['full_name']
    list_filter = [PendingFilter]
    search_fields = ['full_name', 'phone', 'email', 'message', 'vehicle__title']
    search_help_text = 'Buscá por nombre, teléfono o auto.'
    ordering = ['is_contacted', '-created_at']
    list_per_page = 30
    actions = ['mark_contacted', 'mark_pending']
    readonly_fields = ['full_name', 'phone', 'email', 'vehicle', 'message', 'source', 'created_at', 'reply_button']
    fieldsets = (
        ('Cliente', {'fields': (('full_name', 'phone'), 'email', 'reply_button')}),
        ('Consulta', {'fields': ('vehicle', 'message', ('source', 'created_at'))}),
        ('Seguimiento', {
            'fields': ('is_contacted', 'notes'),
            'description': 'Marcala como contactada cuando le respondas. Las notas solo las ven los asesores.',
        }),
    )

    def has_add_permission(self, request):
        return False  # las consultas llegan desde la página

    def changelist_view(self, request, extra_context=None):
        return super().changelist_view(request, {'title': 'Consultas', **(extra_context or {})})

    def get_queryset(self, request):
        # Los clics viejos de WhatsApp guardados como consulta ya estan en las metricas
        return super().get_queryset(request).exclude(source='WHATSAPP_REDIRECT').select_related('vehicle')

    def state(self, obj):
        if obj.is_contacted:
            return format_html('<span class="ga-pill ga-pill-done">Respondida</span>')
        return format_html('<span class="ga-pill ga-pill-new">Sin responder</span>')
    state.short_description = 'Estado'
    state.admin_order_field = 'is_contacted'

    def vehicle_link(self, obj):
        if not obj.vehicle:
            return '—'
        return format_html('<a href="{}" target="_blank" rel="noopener">{} {}</a>',
                           obj.vehicle.get_absolute_url(), obj.vehicle.title, obj.vehicle.year)
    vehicle_link.short_description = 'Auto'

    def short_message(self, obj):
        text = obj.message or ''
        return text if len(text) <= 70 else text[:70] + '…'
    short_message.short_description = 'Mensaje'

    def reply_button(self, obj):
        url = obj.whatsapp_reply_url if obj else ''
        if not url:
            return format_html('<span class="ga-muted">Revisá el teléfono: no parece un celular válido.</span>')
        return format_html('<a class="ga-btn ga-btn-small ga-btn-primary" href="{}" target="_blank" rel="noopener">'
                           'Responder por WhatsApp</a>', url)
    reply_button.short_description = 'Responder'

    @admin.action(description='Marcar como respondidas')
    def mark_contacted(self, request, queryset):
        n = queryset.update(is_contacted=True)
        self.message_user(request, f'{n} consulta{"s" if n != 1 else ""} marcada{"s" if n != 1 else ""} como respondida{"s" if n != 1 else ""}.', messages.SUCCESS)

    @admin.action(description='Marcar como sin responder')
    def mark_pending(self, request, queryset):
        n = queryset.update(is_contacted=False)
        self.message_user(request, f'{n} consulta{"s" if n != 1 else ""} vuelta{"s" if n != 1 else ""} a pendiente{"s" if n != 1 else ""}.', messages.SUCCESS)


@admin.register(WhatsAppClick)
class WhatsAppClickAdmin(admin.ModelAdmin):
    """Metricas: se resumen en el inicio del panel; el detalle queda accesible por URL."""
    list_display = ['vehicle', 'created_at']
    list_filter = ['created_at']
    search_fields = ['vehicle__title']
    date_hierarchy = 'created_at'
    readonly_fields = ['vehicle', 'user_agent', 'created_at']

    def has_module_permission(self, request):
        return False

    def has_add_permission(self, request):
        return False
