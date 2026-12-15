from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from apps.vehicles.models import Vehicle


class PagesSitemap(Sitemap):
    changefreq = 'weekly'

    def items(self):
        return ['core:home', 'vehicles:catalog', 'core:tradein', 'core:about', 'core:contact']

    def location(self, item):
        return reverse(item)

    def priority(self, item):
        return {'core:home': 1.0, 'vehicles:catalog': 0.9, 'core:tradein': 0.8}.get(item, 0.5)


class VehiclesSitemap(Sitemap):
    changefreq = 'daily'
    priority = 0.8

    def items(self):
        return Vehicle.objects.filter(status__in=['AVAILABLE', 'RESERVED']).order_by('-created_at')

    def lastmod(self, obj):
        return obj.updated_at


SITEMAPS = {'paginas': PagesSitemap, 'autos': VehiclesSitemap}
