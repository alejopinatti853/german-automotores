from django.urls import path
from .views import VehicleListView, VehicleDetailView

app_name = 'vehicles'

urlpatterns = [
    path('', VehicleListView.as_view(), name='catalog'),
    path('<slug:slug>/', VehicleDetailView.as_view(), name='detail'),
]
