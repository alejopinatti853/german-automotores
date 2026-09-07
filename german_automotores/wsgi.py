"""
WSGI config for german_automotores project.
"""
import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'german_automotores.settings')
application = get_wsgi_application()
