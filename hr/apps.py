from django.apps import AppConfig


class HrConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.hr'
    verbose_name = 'Quản lý Nhân sự'

    def ready(self):
        # Import signals nếu có
        try:
            import apps.hr.signals  # noqa
        except ImportError:
            pass
