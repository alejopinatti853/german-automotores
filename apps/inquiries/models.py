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
        verbose_name = 'Consulta de Cliente'
        verbose_name_plural = 'Consultas de Clientes'
        ordering = ['-created_at']

    def __str__(self):
        veh_str = f" por {self.vehicle.title}" if self.vehicle else ""
        return f"Consulta de {self.full_name}{veh_str} ({self.created_at.strftime('%d/%m/%Y %H:%M')})"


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
