from django.db import models
from django.urls import reverse
from django.utils.text import slugify
import urllib.parse

class Brand(models.Model):
    name = models.CharField('Marca', max_length=60, unique=True)
    slug = models.SlugField(max_length=80, unique=True, blank=True)
    logo = models.ImageField('Logo', upload_to='brands/', blank=True, null=True)

    class Meta:
        verbose_name = 'Marca'
        verbose_name_plural = 'Marcas'
        ordering = ['name']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class Vehicle(models.Model):
    class FuelType(models.TextChoices):
        NAFTA = 'NAFTA', 'Nafta'
        DIESEL = 'DIESEL', 'Diésel'
        GNC = 'GNC', 'Nafta / GNC'
        HIBRIDO = 'HIBRIDO', 'Híbrido'
        ELECTRICO = 'ELECTRICO', 'Eléctrico'

    class Transmission(models.TextChoices):
        MANUAL = 'MANUAL', 'Manual'
        AUTOMATICA = 'AUTOMATICA', 'Automática'

    class BodyType(models.TextChoices):
        PICKUP = 'PICKUP', 'Pick-up'
        SUV = 'SUV', 'SUV'
        SEDAN = 'SEDAN', 'Sedán'
        HATCHBACK = 'HATCHBACK', 'Hatchback'
        UTILITARIO = 'UTILITARIO', 'Utilitario'
        COUPE = 'COUPE', 'Coupé'
        OTRO = 'OTRO', 'Otro'

    class Status(models.TextChoices):
        AVAILABLE = 'AVAILABLE', 'Disponible'
        RESERVED = 'RESERVED', 'Reservado'
        SOLD = 'SOLD', 'Vendido'

    title = models.CharField('Título de la publicación', max_length=160, help_text='Ej: Toyota Hilux 2.8 TDI SRV 4x4')
    slug = models.SlugField(max_length=190, unique=True, blank=True)
    brand = models.ForeignKey(Brand, on_delete=models.PROTECT, related_name='vehicles', verbose_name='Marca')
    model_name = models.CharField('Modelo', max_length=100, help_text='Ej: Hilux, Gol Trend, Ranger')
    version = models.CharField('Versión / Equipamiento', max_length=100, blank=True, help_text='Ej: 2.8 TDI SRV 4x4 MT')
    year = models.PositiveIntegerField('Año', db_index=True)
    mileage = models.PositiveIntegerField('Kilometraje (KM)', db_index=True)
    price = models.DecimalField('Precio (ARS $)', max_digits=14, decimal_places=2, db_index=True)

    fuel_type = models.CharField('Combustible', max_length=20, choices=FuelType.choices, default=FuelType.NAFTA)
    transmission = models.CharField('Transmisión', max_length=20, choices=Transmission.choices, default=Transmission.MANUAL)
    body_type = models.CharField('Carrocería', max_length=20, choices=BodyType.choices, default=BodyType.SEDAN)
    color = models.CharField('Color', max_length=50, blank=True)
    doors = models.PositiveSmallIntegerField('Puertas', default=5)
    engine = models.CharField('Motor', max_length=80, blank=True, help_text='Ej: 2.8 Turbo Diésel 204 CV')

    status = models.CharField('Estado', max_length=20, choices=Status.choices, default=Status.AVAILABLE, db_index=True)
    is_featured = models.BooleanField('Destacado en Portada', default=False, db_index=True)

    short_description = models.CharField('Descripción Corta', max_length=255, blank=True)
    description = models.TextField('Descripción Detallada', blank=True)

    created_at = models.DateTimeField('Fecha de publicación', auto_now_add=True)
    updated_at = models.DateTimeField('Última actualización', auto_now=True)

    class Meta:
        verbose_name = 'Vehículo'
        verbose_name_plural = 'Vehículos'
        ordering = ['-is_featured', '-created_at']
        indexes = [
            models.Index(fields=['status', 'is_featured', '-created_at']),
            models.Index(fields=['brand', 'year', 'price']),
        ]

    def __str__(self):
        return f"{self.title} ({self.year})"

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(f"{self.brand.name} {self.model_name} {self.year} {self.version}")
            candidate_slug = base_slug
            counter = 1
            while Vehicle.objects.filter(slug=candidate_slug).exclude(pk=self.pk).exists():
                candidate_slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = candidate_slug
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse('vehicles:detail', kwargs={'slug': self.slug})

    @property
    def cover_image(self):
        """Retorna la imagen de portada o la primera imagen asociada."""
        # Usa .all() para aprovechar prefetch_related y evitar una consulta por auto.
        images = list(self.images.all())
        for img in images:
            if img.is_cover:
                return img
        return images[0] if images else None

    def get_whatsapp_url(self, phone_number="5493584156833"):
        """Genera el link directo para consultar por WhatsApp."""
        msg = (
            f"¡Hola Germán Automotores! Me interesa el vehículo: "
            f"{self.title} ({self.year}) por ${self.formatted_price} ARS "
            f"(Ref #{self.pk}). ¿Sigue disponible para coordinar una visita en Río Cuarto?"
        )
        encoded_msg = urllib.parse.quote(msg)
        clean_phone = phone_number.replace("+", "").replace(" ", "").replace("-", "")
        return f"https://wa.me/{clean_phone}?text={encoded_msg}"

    @property
    def formatted_price(self):
        """Formatea el precio en pesos argentinos."""
        return f"{int(self.price):,}".replace(",", ".")

    @property
    def formatted_km(self):
        """Formatea el kilometraje con separador de miles."""
        return f"{int(self.mileage):,}".replace(",", ".")


class VehicleImage(models.Model):
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name='images', verbose_name='Vehículo')
    image = models.ImageField('Fotografía', upload_to='vehicles/%Y/%m/', blank=True, null=True)
    external_url = models.URLField('URL externa de imagen', blank=True, max_length=500,
                                   help_text='URL externa (Unsplash, Cloudinary, etc.). Se usa si no hay archivo local.')
    caption = models.CharField('Leyenda / Descripción', max_length=120, blank=True)
    is_cover = models.BooleanField('Es foto de portada', default=False)
    order = models.PositiveIntegerField('Orden', default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Foto del Vehículo'
        verbose_name_plural = 'Fotos del Vehículo'
        ordering = ['-is_cover', 'order', 'id']

    def __str__(self):
        return f"Foto de {self.vehicle.title} #{self.pk}"

    @property
    def best_url(self):
        """Retorna la mejor URL disponible: archivo local primero, luego URL externa."""
        if self.image and self.image.name:
            try:
                return self.image.url
            except Exception:
                pass
        return self.external_url or ''
