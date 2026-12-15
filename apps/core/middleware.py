from django.conf import settings


class DemoNoIndexMiddleware:
    """En modo demo pide a los buscadores que no indexen ninguna pagina."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if getattr(settings, 'DEMO_MODE', False):
            response['X-Robots-Tag'] = 'noindex, nofollow'
        return response
