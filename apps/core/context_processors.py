import re

from django.conf import settings


def _phone_display(number):
    """5493584156833 -> +54 9 358 415-6833, como se lee en un cartel o una tarjeta."""
    return '+' + re.sub(r'^(\d{2})(\d)(\d{3})(\d{3})(\d+)$', r'\1 \2 \3 \4-\5', str(number))


def _financing():
    from apps.vehicles.models import FinancingTerms
    try:
        return FinancingTerms.load()
    except Exception:
        # Base sin migrar: valores por defecto sin guardar
        return FinancingTerms()

def _asset_version():
    """Versión de los archivos estáticos para que el navegador no use una copia vieja.

    En producción WhiteNoise ya pone un hash en el nombre; en desarrollo usamos la fecha
    de modificación más reciente de los CSS y JS propios.
    """
    from pathlib import Path
    latest = 0
    for folder in getattr(settings, 'STATICFILES_DIRS', []):
        for pattern in ('css/*.css', 'js/*.js'):
            for f in Path(folder).glob(pattern):
                latest = max(latest, int(f.stat().st_mtime))
    return str(latest)


def _maps_links():
    from urllib.parse import quote
    query = quote(getattr(settings, 'DEALERSHIP_MAPS_QUERY', '') or getattr(settings, 'DEALERSHIP_ADDRESS', ''))
    return {
        'DEALERSHIP_MAPS_URL': f'https://www.google.com/maps/search/?api=1&query={query}',
        'DEALERSHIP_DIRECTIONS_URL': f'https://www.google.com/maps/dir/?api=1&destination={query}',
        'DEALERSHIP_MAP_EMBED': f'https://maps.google.com/maps?q={query}&z=16&output=embed',
    }


def dealership_info(request):
    """
    Context processor para proveer datos de contacto y configuración de la concesionaria
    a todos los templates del sitio.
    """
    return {
        'ASSET_VERSION': _asset_version() if settings.DEBUG else '',
        'DEALERSHIP_NAME': getattr(settings, 'DEALERSHIP_NAME', 'Germán Automotores'),
        'DEALERSHIP_CITY': getattr(settings, 'DEALERSHIP_CITY', 'Río Cuarto, Córdoba'),
        'DEALERSHIP_ADDRESS': getattr(settings, 'DEALERSHIP_ADDRESS', ''),
        'DEALERSHIP_STREET': getattr(settings, 'DEALERSHIP_STREET', ''),
        'DEALERSHIP_EMAIL': getattr(settings, 'DEALERSHIP_EMAIL', ''),
        'DEMO_MODE': getattr(settings, 'DEMO_MODE', False),
        'DEALERSHIP_WHATSAPP': getattr(settings, 'DEALERSHIP_WHATSAPP', '5493584156833'),
        'DEALERSHIP_WHATSAPP_DISPLAY': _phone_display(getattr(settings, 'DEALERSHIP_WHATSAPP', '5493584156833')),
        'DEALERSHIP_CURRENCY': getattr(settings, 'DEALERSHIP_CURRENCY', 'ARS'),
        'DEALERSHIP_CURRENCY_SYMBOL': getattr(settings, 'DEALERSHIP_CURRENCY_SYMBOL', '$'),
        'financing': _financing(),
        'DEALERSHIP_ADVISOR_NAME': getattr(settings, 'DEALERSHIP_ADVISOR_NAME', ''),
        'DEALERSHIP_HOURS': getattr(settings, 'DEALERSHIP_HOURS', ''),
        **_maps_links(),
    }
