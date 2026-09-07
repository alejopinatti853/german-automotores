"""
ASGI config for german_automotores project.
"""
import os
from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'german_automotores.settings')
application = get_asgi_application()
