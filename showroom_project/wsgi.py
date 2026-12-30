"""WSGI config for showroom_project."""
import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "showroom_project.settings")

application = get_wsgi_application()
