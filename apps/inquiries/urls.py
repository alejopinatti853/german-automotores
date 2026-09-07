from django.urls import path
from .views import InquiryCreateView, WhatsAppRedirectView

app_name = 'inquiries'

urlpatterns = [
    path('crear/', InquiryCreateView.as_view(), name='create'),
    path('whatsapp/<int:vehicle_id>/', WhatsAppRedirectView.as_view(), name='whatsapp_redirect'),
]
