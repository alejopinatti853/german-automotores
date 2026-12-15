from django.urls import path
from .views import AboutView, ContactView, HomeView, robots_txt

app_name = 'core'

urlpatterns = [
    path('', HomeView.as_view(), name='home'),
    path('nosotros/', AboutView.as_view(), name='about'),
    path('contacto/', ContactView.as_view(), name='contact'),
    path('robots.txt', robots_txt, name='robots'),
]
