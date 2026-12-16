from datetime import timedelta

from django.conf import settings
from django.contrib import admin
from django.db.models import Count, Q
from django.utils import timezone


class GermanAdminSite(admin.AdminSite):
    """Panel de administracion con un inicio pensado para el dia a dia de la agencia."""
    site_header = 'Germán Automotores'
    site_title = 'Panel Germán Automotores'
    index_title = 'Inicio'
    enable_nav_sidebar = False  # mas espacio para las tablas; el inicio tiene los accesos

    def each_context(self, request):
        """Menú de arriba: pocas secciones, siempre a mano."""
        context = super().each_context(request)
        user = request.user
        if not getattr(user, 'is_staff', False):
            return context
        from django.urls import reverse
        path = request.path
        items = [('Inicio', reverse('admin:index'), path == reverse('admin:index'))]
        sections = [
            ('Autos y motos', 'vehicles.view_vehicle', 'admin:vehicles_vehicle_changelist', ['/vehicles/vehicle/', '/vehicles/brand/']),
            ('Consultas', 'inquiries.view_inquiry', 'admin:inquiries_inquiry_changelist', ['/inquiries/']),
            ('Financiación', 'vehicles.view_financingterms', 'admin:vehicles_financingterms_changelist', ['/vehicles/financingterms/']),
            ('La agencia', 'vehicles.view_agencyinfo', 'admin:vehicles_agencyinfo_changelist', ['/vehicles/agencyinfo/']),
            ('Usuarios', 'auth.view_user', 'admin:auth_user_changelist', ['/auth/']),
        ]
        for label, perm, url_name, prefixes in sections:
            if user.has_perm(perm):
                items.append((label, reverse(url_name), any(p in path for p in prefixes)))
        icons = {'Inicio': 'home', 'Autos y motos': 'car', 'Consultas': 'chat', 'Financiación': 'money', 'La agencia': 'text', 'Usuarios': 'users'}
        short = {'Autos y motos': 'Autos', 'Financiación': 'Cuotas', 'La agencia': 'Agencia'}  # barra de abajo en celular
        context['ga_nav'] = [{'label': l, 'short': short.get(l, l), 'url': u, 'active': a, 'icon': icons.get(l, '')}
                             for l, u, a in items]
        if user.has_perm('inquiries.view_inquiry'):
            from apps.inquiries.models import Inquiry
            context['ga_pending'] = (Inquiry.objects.filter(is_contacted=False)
                                     .exclude(source='WHATSAPP_REDIRECT').count())
        return context

    def index(self, request, extra_context=None):
        context = {**self.dashboard(request), **(extra_context or {})}
        return super().index(request, context)

    def dashboard(self, request):
        from apps.inquiries.models import Inquiry, WhatsAppClick
        from apps.vehicles.models import Vehicle

        user = request.user
        data = {}
        if user.has_perm('vehicles.view_vehicle'):
            counts = Vehicle.objects.aggregate(
                available=Count('id', filter=Q(status='AVAILABLE')),
                reserved=Count('id', filter=Q(status='RESERVED')),
                sold=Count('id', filter=Q(status='SOLD')),
                featured=Count('id', filter=Q(status='AVAILABLE', is_featured=True)),
            )
            active = Vehicle.objects.exclude(status='SOLD')
            data.update({
                'stock': counts,
                'no_photos': active.filter(images__isnull=True).select_related('brand')[:5],
                'incomplete_count': active.filter(Vehicle.incomplete_q()).count(),
            })
        if user.has_perm('inquiries.view_inquiry'):
            # Los clics viejos de WhatsApp (antes guardados como consulta) ya se cuentan aparte
            pending = (Inquiry.objects.filter(is_contacted=False)
                       .exclude(source='WHATSAPP_REDIRECT').select_related('vehicle'))
            data.update({
                'pending_count': pending.count(),
                'pending_inquiries': pending[:5],
            })
        if user.has_perm('inquiries.view_whatsappclick') or user.has_perm('vehicles.view_vehicle'):
            since = timezone.now() - timedelta(days=30)
            clicks = WhatsAppClick.objects.filter(created_at__gte=since, vehicle__isnull=False)
            data.update({
                'clicks_30d': clicks.count(),
                # Los más vistos en la página, con sus clics a WhatsApp del mes
                'top_vehicles': (
                    Vehicle.objects.exclude(status='SOLD').filter(view_count__gt=0)
                    .annotate(clicks=Count('whatsapp_clicks', filter=Q(whatsapp_clicks__created_at__gte=since)))
                    .order_by('-view_count')[:5]
                ),
            })
        # En Vercel, sin bucket configurado las fotos subidas no se guardan
        data['storage_missing'] = getattr(settings, 'ON_VERCEL', False) and not getattr(settings, 'STORAGE_BUCKET', '')
        return data
