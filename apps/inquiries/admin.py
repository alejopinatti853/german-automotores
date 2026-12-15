from django.contrib import admin, messages
from django.shortcuts import get_object_or_404, redirect
from django.urls import path, reverse
from django.utils.html import format_html
from django.utils.timesince import timesince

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
    list_display = ['state', 'client', 'vehicle_link', 'short_message', 'when', 'reply_button']
    list_display_links = ['client']
    list_display_links = ['client']
    change_list_template = 'admin/ga_change_list.html'
    list_filter = [PendingFilter]
    search_fields = ['full_name', 'phone', 'email', 'message', 'vehicle__title']
    search_help_text = None
    ordering = ['is_contacted', '-created_at']
    list_per_page = 30
    actions = ['mark_contacted', 'mark_pending']
    readonly_fields = ['full_name', 'phone', 'email', 'vehicle', 'message', 'source', 'created_at', 'reply_button']
    fieldsets = (
        ('Cliente', {'fields': (('full_name', 'phone'), 'email', 'reply_button')}),
        ('Consulta', {'fields': ('vehicle', 'message', ('source', 'created_at'))}),
        ('Seguimiento', {
            'fields': ('is_contacted', 'notes'),
            'description': 'Al tocar "Responder" queda marcada como contactada. Las notas solo las ven los asesores.',
        }),
    )

    def has_add_permission(self, request):
        return False  # las consultas llegan desde la página

    def get_urls(self):
        reply = path('<int:pk>/responder/', self.admin_site.admin_view(self.reply_view), name='inquiries_inquiry_reply')
        return [reply] + super().get_urls()

    def reply_view(self, request, pk):
        """Abre WhatsApp con el cliente y deja la consulta como respondida (un toque desde el celular)."""
        inquiry = get_object_or_404(Inquiry, pk=pk)
        url = inquiry.whatsapp_reply_url
        if not url or not self.has_view_permission(request, inquiry):
            return redirect('admin:inquiries_inquiry_change', pk)
        if not inquiry.is_contacted and self.has_change_permission(request, inquiry):
            Inquiry.objects.filter(pk=pk).update(is_contacted=True)
        return redirect(url)

    def changeform_view(self, request, object_id=None, form_url='', extra_context=None):
        context = {'show_save_and_add_another': False, 'title': 'Consulta', **(extra_context or {})}
        if object_id:
            inquiry = self.get_object(request, object_id)
            if inquiry:
                context.setdefault('subtitle', f'{inquiry.full_name} · {timesince(inquiry.created_at).split(",")[0]}')
        return super().changeform_view(request, object_id, form_url, context)

    def changelist_view(self, request, extra_context=None):
        base = Inquiry.objects.exclude(source='WHATSAPP_REDIRECT')
        pending = base.filter(is_contacted=False).count()
        total = base.count()
        current = request.GET.get('is_contacted__exact', '')
        tabs = [
            {'label': 'Todas', 'url': '?', 'count': total, 'active': current == ''},
            {'label': 'Sin responder', 'url': '?is_contacted__exact=0', 'count': pending, 'active': current == '0'},
            {'label': 'Respondidas', 'url': '?is_contacted__exact=1', 'count': total - pending, 'active': current == '1'},
        ]
        return super().changelist_view(request, {'title': 'Consultas', 'status_tabs': tabs, **(extra_context or {})})

    def get_queryset(self, request):
        # Los clics viejos de WhatsApp guardados como consulta ya estan en las metricas
        return super().get_queryset(request).exclude(source='WHATSAPP_REDIRECT').select_related('vehicle')

    def state(self, obj):
        if obj.is_contacted:
            return format_html('<span class="ga-pill ga-pill-done">Respondida</span>')
        return format_html('<span class="ga-pill ga-pill-new">Nueva</span>')
    state.short_description = 'Estado'
    state.admin_order_field = 'is_contacted'

    def client(self, obj):
        return format_html('<span class="ga-car-name">{}</span><span class="ga-muted">{}</span>', obj.full_name, obj.phone)
    client.short_description = 'Cliente'
    client.admin_order_field = 'full_name'

    def when(self, obj):
        return format_html('<span class="ga-muted ga-nowrap">hace {}</span>', timesince(obj.created_at).split(',')[0])
    when.short_description = 'Llegó'
    when.admin_order_field = 'created_at'

    def vehicle_link(self, obj):
        if not obj.vehicle:
            return format_html('<span class="ga-muted ga-no-car">—</span>')
        return format_html('<a href="{}" target="_blank" rel="noopener">{} {}</a>',
                           obj.vehicle.get_absolute_url(), obj.vehicle.title, obj.vehicle.year)
    vehicle_link.short_description = 'Auto'

    def short_message(self, obj):
        text = obj.message or ''
        return text if len(text) <= 60 else text[:60] + '…'
    short_message.short_description = 'Mensaje'

    def reply_button(self, obj):
        url = obj.whatsapp_reply_url if obj else ''
        if not url:
            return format_html('<span class="ga-muted">Revisá el teléfono: no parece un celular válido.</span>')
        return format_html('<a class="ga-btn ga-btn-small ga-btn-wa" href="{}" target="_blank" rel="noopener" '
                           'title="Abre WhatsApp y la marca como respondida">Responder</a>',
                           reverse('admin:inquiries_inquiry_reply', args=[obj.pk]))
    reply_button.short_description = ''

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
