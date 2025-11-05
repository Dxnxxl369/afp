from django.apps import AppConfig


class ApiConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'api'
    
    def ready(self):
        # Import signals to ensure handlers are connected when Django starts
        try:
            from . import signals  # noqa: F401
        except Exception as e:
            # Non-fatal: log to stdout for debugging
            print(f"Error importing api.signals: {e}")
