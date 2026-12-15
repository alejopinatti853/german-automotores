from django.urls import path
from .views import VehicleCompareView, VehicleDetailView, VehicleListView

app_name = 'vehicles'

urlpatterns = [
    path('', VehicleListView.as_view(), name='catalog'),
    path('comparar/', VehicleCompareView.as_view(), name='compare'),
    path('<slug:slug>/', VehicleDetailView.as_view(), name='detail'),
]
