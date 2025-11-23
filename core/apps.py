from django.apps import AppConfig


class CoreConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'core'
    verbose_name = 'Core Management'
    
    """ def ready(self):
        from django.db.utils import OperationalError, ProgrammingError
        try:
            from .menu import register_core_menus
            register_core_menus()
        except (OperationalError, ProgrammingError):
            # Skip execution when DB is not ready (e.g., during migrations)
            pass """

    def ready(self):
        from django.db.models.signals import post_migrate

        def register_menus(sender, **kwargs):
            from .menu import register_core_menus
            try:
                register_core_menus()
            except Exception:
                # Ignore errors if DB or migrations are not in a usable state
                pass

        # Register menus only after core app migrations run
        post_migrate.connect(register_menus, sender=self)
