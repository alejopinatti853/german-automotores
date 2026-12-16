from django.urls import path
from .views import AboutView, ContactView, HomeView, SavedView, TradeInView, robots_txt

app_name = 'core'

urlpatterns = [
    path('', HomeView.as_view(), name='home'),
    path('nosotros/', AboutView.as_view(), name='about'),
    path('contacto/', ContactView.as_view(), name='contact'),
    path('tu-usado/', TradeInView.as_view(), name='tradein'),
    path('guardados/', SavedView.as_view(), name='saved'),
    path('robots.txt', robots_txt, name='robots'),
]
