from django.urls import path
from django.views.generic import RedirectView
from .views import VehicleDetailView, VehicleListView

app_name = 'vehicles'

urlpatterns = [
    path('', VehicleListView.as_view(), name='catalog'),
    # El comparador se quitó: los enlaces viejos vuelven al catálogo
    path('comparar/', RedirectView.as_view(pattern_name='vehicles:catalog', permanent=False)),
    path('<slug:slug>/', VehicleDetailView.as_view(), name='detail'),
]
