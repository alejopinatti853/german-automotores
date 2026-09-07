"""
URL configuration for german_automotores project.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('apps.core.urls', namespace='core')),
    path('catalogo/', include('apps.vehicles.urls', namespace='vehicles')),
    path('consultas/', include('apps.inquiries.urls', namespace='inquiries')),
]

# Servir media files en desarrollo
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

# Personalizacion del encabezado de Django Admin
admin.site.site_header = "Germán Automotores - Panel de Control"
admin.site.site_title = "Germán Automotores Admin"
admin.site.index_title = "Gestión de Catálogo y Consultas"
