"""Datos estructurados (schema.org) para que Google entienda la agencia y cada auto."""
import json

from django import template
from django.conf import settings
from django.templatetags.static import static
from django.urls import reverse
from django.utils.safestring import mark_safe

from apps.core.utils import absolute_image_url

register = template.Library()


def _script(data):
    # Escapa < > & para que el JSON no pueda cerrar la etiqueta <script>
    text = json.dumps(data, ensure_ascii=False)
    text = text.replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')
    return mark_safe(f'<script type="application/ld+json">{text}</script>')


def _dealer(request):
    lat, _, lng = getattr(settings, 'DEALERSHIP_GEO', '').partition(',')
    data = {
        '@type': 'AutoDealer',
        'name': settings.DEALERSHIP_NAME,
        'url': request.build_absolute_uri(reverse('core:home')),
        'image': request.build_absolute_uri(static('img/og-default.png')),
        'logo': request.build_absolute_uri(static('img/icon-512.png')),
        'telephone': '+' + settings.DEALERSHIP_WHATSAPP,
        'address': {
            '@type': 'PostalAddress',
            'streetAddress': settings.DEALERSHIP_STREET,
            'addressLocality': 'Río Cuarto',
            'addressRegion': 'Córdoba',
            'postalCode': settings.DEALERSHIP_POSTAL_CODE,
            'addressCountry': 'AR',
        },
    }
    if lat and lng:
        data['geo'] = {'@type': 'GeoCoordinates', 'latitude': float(lat), 'longitude': float(lng)}
    return data


@register.simple_tag(takes_context=True)
def dealer_jsonld(context):
    request = context['request']
    return _script({'@context': 'https://schema.org', **_dealer(request)})


@register.simple_tag(takes_context=True)
def vehicle_jsonld(context, vehicle):
    request = context['request']
    availability = {
        'AVAILABLE': 'https://schema.org/InStock',
        'RESERVED': 'https://schema.org/LimitedAvailability',
        'SOLD': 'https://schema.org/SoldOut',
    }.get(vehicle.status, 'https://schema.org/InStock')
    images = [absolute_image_url(request, img) for img in vehicle.images.all()]
    data = {
        '@context': 'https://schema.org',
        '@type': 'Car',
        'name': f'{vehicle.brand.name} {vehicle.model_name} {vehicle.version}'.strip(),
        'brand': {'@type': 'Brand', 'name': vehicle.brand.name},
        'model': vehicle.model_name,
        'vehicleModelDate': str(vehicle.year),
        'mileageFromOdometer': {'@type': 'QuantitativeValue', 'value': int(vehicle.mileage), 'unitCode': 'KMT'},
        'fuelType': vehicle.get_fuel_type_display(),
        'vehicleTransmission': vehicle.get_transmission_display(),
        'bodyType': vehicle.get_body_type_display(),
        'numberOfDoors': vehicle.doors,
        'itemCondition': 'https://schema.org/NewCondition' if vehicle.condition == '0KM' else 'https://schema.org/UsedCondition',
        'url': request.build_absolute_uri(vehicle.get_absolute_url()),
        'image': [i for i in images if i],
        'offers': {
            '@type': 'Offer',
            'price': str(int(vehicle.price)),
            'priceCurrency': vehicle.currency,
            'availability': availability,
            'seller': _dealer(request),
        },
    }
    if vehicle.color:
        data['color'] = vehicle.color
    if vehicle.engine:
        data['vehicleEngine'] = {'@type': 'EngineSpecification', 'name': vehicle.engine}
    return _script(data)
