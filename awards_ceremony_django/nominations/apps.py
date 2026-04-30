from django.apps import AppConfig


class NominationsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'nominations'
    
    def ready(self):
        """Import and register signals when the app is ready."""
        import nominations.signals
