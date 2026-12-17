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
        # Motos: el tipo define si la unidad es una moto
        MOTO_CALLE = 'MOTO_CALLE', 'Calle / Naked'
        MOTO_ENDURO = 'MOTO_ENDURO', 'Enduro / Cross'
        MOTO_SCOOTER = 'MOTO_SCOOTER', 'Scooter'

    MOTO_TYPES = ('MOTO_CALLE', 'MOTO_ENDURO', 'MOTO_SCOOTER')

    class Condition(models.TextChoices):
        USADO = 'USADO', 'Usado'
        CERO_KM = '0KM', '0 km'

    class Traction(models.TextChoices):
        DELANTERA = '4X2D', 'Delantera (4x2)'
        TRASERA = '4X2T', 'Trasera (4x2)'
        CUATRO = '4X4', '4x4'
        INTEGRAL = 'AWD', 'Integral (AWD)'

    class Highlight(models.TextChoices):
        """Etiqueta opcional que marca Germán. Solo se muestra si él la elige: nunca se pone sola."""
        ENTREGA = 'ENTREGA', 'Entrega inmediata'
        BAJO = 'BAJO', 'Bajó de precio'
        UNICO = 'UNICO', 'Único dueño'

    class Status(models.TextChoices):
        AVAILABLE = 'AVAILABLE', 'Disponible'
        RESERVED = 'RESERVED', 'Reservado'
        SOLD = 'SOLD', 'Vendido'

    title = models.CharField('Título de la publicación', max_length=160, blank=True,
                             help_text='Si lo dejás vacío se arma solo con marca, modelo y versión.')
    slug = models.SlugField(max_length=190, unique=True, blank=True)
    brand = models.ForeignKey(Brand, on_delete=models.PROTECT, related_name='vehicles', verbose_name='Marca')
    model_name = models.CharField('Modelo', max_length=100, help_text='Ej: Hilux, Gol Trend, Ranger')
    version = models.CharField('Versión / Equipamiento', max_length=100, blank=True, help_text='Ej: 2.8 TDI SRV 4x4 MT')
    year = models.PositiveIntegerField('Año', db_index=True)
    mileage = models.PositiveIntegerField('Kilometraje (KM)', db_index=True)
    class Currency(models.TextChoices):
        ARS = 'ARS', 'Pesos ($)'
        USD = 'USD', 'Dólares (US$)'

    price = models.DecimalField('Precio', max_digits=14, decimal_places=2, db_index=True)
    currency = models.CharField('Moneda', max_length=3, choices=Currency.choices, default=Currency.ARS)

    fuel_type = models.CharField('Combustible', max_length=20, choices=FuelType.choices, default=FuelType.NAFTA)
    transmission = models.CharField('Transmisión', max_length=20, choices=Transmission.choices, default=Transmission.MANUAL)
    body_type = models.CharField('Tipo', max_length=20, choices=BodyType.choices, default=BodyType.SEDAN)
    displacement = models.PositiveSmallIntegerField('Cilindrada (cc)', null=True, blank=True,
                                                    help_text='Solo motos. Ej: 150')
    color = models.CharField('Color', max_length=50, blank=True)
    doors = models.PositiveSmallIntegerField('Puertas', default=5)
    engine = models.CharField('Motor', max_length=80, blank=True, help_text='Ej: 2.8 Turbo Diésel 204 CV')
    traction = models.CharField('Tracción', max_length=10, choices=Traction.choices, blank=True)
    safety_equipment = models.TextField('Equipamiento de seguridad', blank=True,
                                        help_text='Un ítem por línea. Ej: 6 airbags')
    comfort_equipment = models.TextField('Equipamiento de confort', blank=True,
                                         help_text='Un ítem por línea. Ej: Climatizador bizona')

    condition = models.CharField('Condición', max_length=10, choices=Condition.choices,
                                 default=Condition.USADO, db_index=True)
    status = models.CharField('Estado', max_length=20, choices=Status.choices, default=Status.AVAILABLE, db_index=True)
    is_featured = models.BooleanField('En portada', default=False, db_index=True)
    highlight = models.CharField('Etiqueta', max_length=12, choices=Highlight.choices, blank=True,
                                 help_text='Opcional. Aparece sobre la foto en el stock y en la ficha.')
    view_count = models.PositiveIntegerField('Visitas', default=0, editable=False)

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

    def build_title(self):
        return ' '.join(p for p in [self.brand.name, self.model_name, self.version] if p).strip()

    def save(self, *args, **kwargs):
        if self.is_moto:
            self.traction = ''  # las motos no llevan tracción ni puertas en la ficha
        if not self.title.strip():
            self.title = self.build_title()
        if not self.slug:
            base_slug = slugify(f"{self.brand.name} {self.model_name} {self.year} {self.version}")
            candidate_slug = base_slug
            counter = 1
            while Vehicle.objects.filter(slug=candidate_slug).exclude(pk=self.pk).exists():
                candidate_slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = candidate_slug
        super().save(*args, **kwargs)

    @classmethod
    def incomplete_q(cls):
        """Ficha incompleta: autos sin motor o tracción, motos sin motor o cilindrada."""
        from django.db.models import Q
        moto = Q(body_type__in=cls.MOTO_TYPES)
        return Q(engine='') | (~moto & Q(traction='')) | (moto & Q(displacement__isnull=True))

    @property
    def is_moto(self):
        return self.body_type in self.MOTO_TYPES

    @property
    def key_specs(self):
        """Los 3 datos de la fila de la tarjeta: autos km | caja | combustible; motos cc | km | combustible."""
        fuel = self.get_fuel_type_display()
        if self.is_moto:
            return [f'{self.displacement} cc' if self.displacement else 'Cilindrada a confirmar', f'{self.formatted_km} km', fuel]
        return [f'{self.formatted_km} km', self.get_transmission_display(), fuel]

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

    @property
    def photo_credits(self):
        """Fotos de terceros: la ficha las marca como ilustrativas y cita a cada autor una vez.
        Devuelve (cantidad de fotos con crédito, [(crédito, link), ...] sin repetidos)."""
        credited = [img for img in self.images.all() if img.credit]
        unique = {}
        for img in credited:
            unique.setdefault(img.credit, img.credit_url)  # mismo autor: se cita una vez, con el link de su primera foto
        return len(credited), list(unique.items())

    def get_whatsapp_url(self, phone_number="5493584156833"):
        """Genera el link directo para consultar por WhatsApp."""
        msg = (
            f"¡Hola Germán Automotores! Me interesa el vehículo: "
            f"{self.title} ({self.year}) por {self.price_symbol} {self.formatted_price} "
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
    def is_new_arrival(self):
        """Publicado en los últimos 7 días (etiqueta "Nuevo ingreso")."""
        from datetime import timedelta
        from django.utils import timezone
        return bool(self.created_at) and self.created_at >= timezone.now() - timedelta(days=7)

    @property
    def price_symbol(self):
        return 'US$' if self.currency == self.Currency.USD else '$'

    @property
    def min_down_payment(self):
        """Anticipo minimo de referencia segun las condiciones de financiacion."""
        pct = FinancingTerms.load().min_down_pct
        return int(self.price * pct / 100)

    @property
    def formatted_min_down_payment(self):
        return f"{self.min_down_payment:,}".replace(",", ".")

    @property
    def safety_list(self):
        return [l.strip(' -•\t') for l in self.safety_equipment.splitlines() if l.strip(' -•\t')]

    @property
    def comfort_list(self):
        return [l.strip(' -•\t') for l in self.comfort_equipment.splitlines() if l.strip(' -•\t')]

    @property
    def formatted_km(self):
        """Formatea el kilometraje con separador de miles."""
        return f"{int(self.mileage):,}".replace(",", ".")


class VehicleImage(models.Model):
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name='images', verbose_name='Vehículo')
    image = models.ImageField('Fotografía', upload_to='vehicles/%Y/%m/', blank=True, null=True)
    external_url = models.URLField('URL externa de imagen', blank=True, max_length=500,
                                   help_text='URL externa (Unsplash, Cloudinary, etc.). Se usa si no hay archivo local.')
    caption = models.CharField('Leyenda (opcional)', max_length=120, blank=True)
    credit = models.CharField('Crédito (fotos de terceros)', max_length=160, blank=True,
                              help_text='Autor y licencia, si la foto no es de la agencia. Ej.: Just a Man, CC BY 4.0. '
                                        'Si se completa, la foto se muestra como ilustrativa.')
    credit_url = models.URLField('Link a la foto original', max_length=500, blank=True)
    is_cover = models.BooleanField('Portada', default=False)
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


class FinancingTerms(models.Model):
    """Condiciones de financiacion (registro unico, editable desde el admin)."""
    enabled = models.BooleanField(
        'Mostrar anticipo y cuotas en la página', default=True,
        help_text='Destildalo si la agencia no trabaja con anticipo ni cuotas: se ocultan el '
                  '"Anticipo desde", la sección de financiación y las menciones a cuotas. '
                  'Los autos siguen mostrando su precio.')
    min_down_pct = models.PositiveSmallIntegerField(
        'Anticipo mínimo (%)', default=40,
        help_text='Porcentaje mínimo del precio que se paga como anticipo (efectivo o usado).')
    annual_rate_pct = models.DecimalField(
        'Tasa nominal anual (TNA %)', max_digits=6, decimal_places=2, default=60,
        help_text='Solo se usa para el ejemplo de cuota de esta pantalla.')
    usd_rate = models.PositiveIntegerField(
        'Dólar de referencia ($ por US$)', default=1500,
        help_text='Solo para ordenar y filtrar por precio cuando hay autos en dólares y en pesos. '
                  'No se muestra en la página. Actualizalo cada tanto.')
    installment_options = models.CharField(
        'Plazos disponibles (cuotas)', max_length=60, default='12,24,36',
        help_text='Separados por coma. Ej: 12,18,24,36')
    disclaimer = models.CharField(
        'Aclaración', max_length=255,
        default='Cuota estimada en sistema francés. Sujeto a aprobación crediticia; no incluye gastos de otorgamiento, seguro ni prenda.')
    updated_at = models.DateTimeField('Última actualización', auto_now=True)

    class Meta:
        verbose_name = 'Condiciones de financiación'
        verbose_name_plural = 'Condiciones de financiación'

    def __str__(self):
        if not self.enabled:
            return "Financiación oculta en la página"
        return f"Anticipo {self.min_down_pct}% · TNA {self.annual_rate_pct}% · {self.installment_options} cuotas"

    _cache = None  # (objeto, momento de carga)
    CACHE_SECONDS = 60

    def save(self, *args, **kwargs):
        self.pk = 1  # registro unico
        super().save(*args, **kwargs)
        FinancingTerms._cache = None

    @classmethod
    def load(cls):
        import time
        cached = cls._cache
        if cached and time.monotonic() - cached[1] < cls.CACHE_SECONDS:
            return cached[0]
        obj, _ = cls.objects.get_or_create(pk=1)
        cls._cache = (obj, time.monotonic())
        return obj

    @property
    def installments(self):
        out = []
        for part in self.installment_options.split(','):
            part = part.strip()
            if part.isdigit() and int(part) > 0:
                out.append(int(part))
        return sorted(set(out)) or [12]

    @property
    def max_installments(self):
        return max(self.installments)


AGENCY_TEXT_DEFAULT = (
    'Germán Automotores es una agencia de Río Cuarto (Ing. Manuel Pizarro 234) especializada en la '
    'comercialización de vehículos seleccionados. Con experiencia y atención personalizada, brindamos '
    'asesoramiento integral, toma de permutas y opciones de financiación para que compres o cambies tu '
    'auto con confianza.'
)


class AgencyInfo(models.Model):
    """Textos de la página La agencia (registro único, editable desde el admin)."""
    about_text = models.TextField(
        'Texto de la agencia', blank=True, default=AGENCY_TEXT_DEFAULT,
        help_text='Se ve en la página La agencia, debajo del título. Dejá una línea en blanco para separar párrafos. '
                  'Si lo dejás vacío, no se muestra.')
    updated_at = models.DateTimeField('Última actualización', auto_now=True)

    class Meta:
        verbose_name = 'La agencia'
        verbose_name_plural = 'La agencia'

    def __str__(self):
        return 'Textos de La agencia'

    def save(self, *args, **kwargs):
        self.pk = 1  # registro unico
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj
