from django.shortcuts import redirect, get_object_or_404
from django.views.generic import CreateView, View
from django.contrib import messages
from django.conf import settings
import re

from .models import Inquiry, WhatsAppClick
from .forms import InquiryForm, TOPIC_CHOICES
from apps.vehicles.models import Vehicle

class InquiryCreateView(CreateView):
    model = Inquiry
    form_class = InquiryForm

    def form_valid(self, form):
        inquiry = form.save(commit=False)
        if not inquiry.message.strip():
            inquiry.message = (
                f"Consulta por {inquiry.vehicle.title} ({inquiry.vehicle.year})"
                if inquiry.vehicle else "Consulta general"
            )
        topic = dict(TOPIC_CHOICES).get(form.cleaned_data.get('topic') or '')
        if topic:
            inquiry.message = f"Motivo: {topic}\n{inquiry.message}"
        inquiry.source = 'CATALOG_DETAIL' if inquiry.vehicle else 'CONTACT_FORM'
        inquiry.save()
        messages.success(
            self.request,
            "¡Muchas gracias por contactarnos! Un asesor de Germán Automotores te responderá a la brevedad."
        )
        if inquiry.vehicle:
            return redirect('vehicles:detail', slug=inquiry.vehicle.slug)
        return redirect('core:contact')

    def form_invalid(self, form):
        messages.error(
            self.request,
            "Por favor verifica los campos obligatorios del formulario."
        )
        if form.cleaned_data.get('vehicle'):
            return redirect('vehicles:detail', slug=form.cleaned_data['vehicle'].slug)
        return redirect('core:contact')


# Bots, crawlers y generadores de vista previa (incluido el de WhatsApp) no cuentan como clic.
BOT_USER_AGENT_RE = re.compile(
    r'bot|crawl|spider|slurp|preview|facebookexternalhit|whatsapp|telegram|'
    r'curl|wget|python-requests|httpclient|headless',
    re.IGNORECASE,
)


class WhatsAppRedirectView(View):
    """
    Registra el clic en WhatsApp (solo de personas, no bots) y redirige a WhatsApp
    con el mensaje precargado.
    """
    def get(self, request, vehicle_id):
        vehicle = get_object_or_404(Vehicle, id=vehicle_id)
        user_agent = request.META.get('HTTP_USER_AGENT', '')

        if user_agent and not BOT_USER_AGENT_RE.search(user_agent):
            WhatsAppClick.objects.create(vehicle=vehicle, user_agent=user_agent[:255])

        phone = getattr(settings, 'DEALERSHIP_WHATSAPP', '5493584156833')
        return redirect(vehicle.get_whatsapp_url(phone))

    def head(self, request, vehicle_id):
        # Las peticiones HEAD (chequeos de links) no registran clics.
        vehicle = get_object_or_404(Vehicle, id=vehicle_id)
        phone = getattr(settings, 'DEALERSHIP_WHATSAPP', '5493584156833')
        return redirect(vehicle.get_whatsapp_url(phone))
