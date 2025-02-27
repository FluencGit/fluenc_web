from django.apps import AppConfig
import whisper
import os

class OrgConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "org"

    def ready(self):
        import org.signals  # noqa
