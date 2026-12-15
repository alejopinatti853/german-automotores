import re
import urllib.parse

from django.db import models
from apps.vehicles.models import Vehicle

class Inquiry(models.Model):
    SOURCE_CHOICES = [
        ('CATALOG_DETAIL', 'Ficha del vehículo'),
        ('CONTACT_FORM', 'Formulario de contacto'),
        ('WHATSAPP_REDIRECT', 'Click en WhatsApp'),
    ]

    vehicle = models.ForeignKey(
        Vehicle,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='inquiries',
        verbose_name='Vehículo de interés'
    )
    full_name = models.CharField('Nombre y Apellido', max_length=120)
    phone = models.CharField('Teléfono / WhatsApp', max_length=30)
    email = models.EmailField('Correo Electrónico', blank=True)
    message = models.TextField('Mensaje / Consulta')
    source = models.CharField('Origen', max_length=30, choices=SOURCE_CHOICES, default='CATALOG_DETAIL')
    is_contacted = models.BooleanField('¿Contactado?', default=False)
    notes = models.TextField('Notas internas del asesor', blank=True)
    created_at = models.DateTimeField('Fecha de recepción', auto_now_add=True)

    class Meta:
        verbose_name = 'Consulta'
        verbose_name_plural = 'Consultas'
        ordering = ['-created_at']

    def __str__(self):
        veh_str = f" por {self.vehicle.title}" if self.vehicle else ""
        return f"Consulta de {self.full_name}{veh_str} ({self.created_at.strftime('%d/%m/%Y %H:%M')})"

    @property
    def whatsapp_number(self):
        """Convierte lo que escribio el cliente al formato de wa.me (549 + area + numero)."""
        digits = re.sub(r'\D', '', self.phone or '')
        if digits.startswith('00'):
            digits = digits[2:]
        if digits.startswith('549'):
            pass
        elif digits.startswith('54'):
            digits = '549' + digits[2:]
        else:
            digits = digits.lstrip('0')
            # Quita el 15 de celulares escritos como 358 15 1234567
            if len(digits) == 12:
                for area_len in (2, 3, 4):
                    if digits[area_len:area_len + 2] == '15':
                        digits = digits[:area_len] + digits[area_len + 2:]
                        break
            digits = '549' + digits
        return digits if len(digits) == 13 else ''

    @property
    def whatsapp_reply_url(self):
        number = self.whatsapp_number
        if not number:
            return ''
        first_name = (self.full_name or '').split(' ')[0]
        about = f" por el {self.vehicle.title} {self.vehicle.year}" if self.vehicle else ''
        text = f"Hola {first_name}, te escribo de Germán Automotores por tu consulta{about}."
        return f"https://wa.me/{number}?text={urllib.parse.quote(text)}"


class WhatsAppClick(models.Model):
    """
    Registro de clics en los botones de WhatsApp de cada vehiculo.
    Se guarda aparte de las consultas para no mezclar metricas con leads reales.
    """
    vehicle = models.ForeignKey(
        Vehicle,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='whatsapp_clicks',
        verbose_name='Vehículo'
    )
    user_agent = models.CharField('Navegador', max_length=255, blank=True)
    created_at = models.DateTimeField('Fecha del clic', auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = 'Clic en WhatsApp'
        verbose_name_plural = 'Clics en WhatsApp'
        ordering = ['-created_at']

    def __str__(self):
        veh = self.vehicle.title if self.vehicle else 'vehículo eliminado'
        return f"Clic WhatsApp en {veh} ({self.created_at.strftime('%d/%m/%Y %H:%M')})"
