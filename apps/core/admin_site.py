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

    def index(self, request, extra_context=None):
        context = {**self.dashboard(request), **(extra_context or {})}
        return super().index(request, context)

    def dashboard(self, request):
        from apps.inquiries.models import Inquiry, WhatsAppClick
        from apps.vehicles.models import FinancingTerms, Vehicle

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
                'no_photos': active.filter(images__isnull=True).select_related('brand')[:8],
                'incomplete': active.filter(Q(engine='') | Q(traction='')).exclude(images__isnull=True)
                                    .select_related('brand')[:8],
            })
        if user.has_perm('inquiries.view_inquiry'):
            # Los clics viejos de WhatsApp (antes guardados como consulta) ya se cuentan aparte
            pending = (Inquiry.objects.filter(is_contacted=False)
                       .exclude(source='WHATSAPP_REDIRECT').select_related('vehicle'))
            data.update({
                'pending_count': pending.count(),
                'pending_inquiries': pending[:6],
            })
        if user.has_perm('inquiries.view_whatsappclick') or user.has_perm('vehicles.view_vehicle'):
            since = timezone.now() - timedelta(days=30)
            clicks = WhatsAppClick.objects.filter(created_at__gte=since, vehicle__isnull=False)
            data.update({
                'clicks_30d': clicks.count(),
                'top_vehicles': (
                    clicks.values('vehicle_id', 'vehicle__title', 'vehicle__year')
                    .annotate(total=Count('id')).order_by('-total')[:5]
                ),
            })
        if user.has_perm('vehicles.view_financingterms'):
            data['financing'] = FinancingTerms.load()
        # En Vercel, sin bucket configurado las fotos subidas no se guardan
        data['storage_missing'] = getattr(settings, 'ON_VERCEL', False) and not getattr(settings, 'STORAGE_BUCKET', '')
        return data
