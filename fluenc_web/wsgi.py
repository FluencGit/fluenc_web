"""
WSGI config for fluenc_web project.

It exposes the WSGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/4.2/howto/deployment/wsgi/
"""

import os
import whisper
from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'fluenc_web.settings')
# whisper_model = None
application = get_wsgi_application()
# Preload the Whisper model for Gunicorn with preload_app=True
# try:
#     whisper_model = whisper.load_model("base")
#     print("Whisper model preloaded globally.")
# except Exception as e:
#     print(f"Error loading Whisper model: {e}")
 
# Attach the preloaded model to the application object
# application = get_wsgi_application()
# application.whisper_model = whisper_model