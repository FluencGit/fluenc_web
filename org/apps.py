from django.apps import AppConfig
import whisper
import os
import tempfile
class OrgConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "org"

    def ready(self):
        import org.signals  # noqa
        if os.getenv("RUN_MAIN") != "true":  # Skip during autoreloader's reinitialization
            return
        try:
            # Load the Whisper model
            self.whisper_model = whisper.load_model("base")
            print("Whisper model loaded globally.")
        except Exception as e:
            print(f"Error loading Whisper model: {e}")