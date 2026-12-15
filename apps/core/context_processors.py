from django.conf import settings


def _financing():
    from apps.vehicles.models import FinancingTerms
    try:
        return FinancingTerms.load()
    except Exception:
        # Base sin migrar: valores por defecto sin guardar
        return FinancingTerms()

def dealership_info(request):
    """
    Context processor para proveer datos de contacto y configuración de la concesionaria
    a todos los templates del sitio.
    """
    return {
        'DEALERSHIP_NAME': getattr(settings, 'DEALERSHIP_NAME', 'Germán Automotores'),
        'DEALERSHIP_CITY': getattr(settings, 'DEALERSHIP_CITY', 'Río Cuarto, Córdoba'),
        'DEALERSHIP_ADDRESS': getattr(settings, 'DEALERSHIP_ADDRESS', ''),
        'DEALERSHIP_EMAIL': getattr(settings, 'DEALERSHIP_EMAIL', ''),
        'DEMO_MODE': getattr(settings, 'DEMO_MODE', False),
        'DEALERSHIP_WHATSAPP': getattr(settings, 'DEALERSHIP_WHATSAPP', '5493584156833'),
        'DEALERSHIP_CURRENCY': getattr(settings, 'DEALERSHIP_CURRENCY', 'ARS'),
        'DEALERSHIP_CURRENCY_SYMBOL': getattr(settings, 'DEALERSHIP_CURRENCY_SYMBOL', '$'),
        'financing': _financing(),
        'DEALERSHIP_ADVISOR_NAME': getattr(settings, 'DEALERSHIP_ADVISOR_NAME', ''),
        'DEALERSHIP_HOURS': getattr(settings, 'DEALERSHIP_HOURS', ''),
    }
