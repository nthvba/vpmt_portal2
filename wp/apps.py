from django.apps import AppConfig


class WpConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.wp'
    verbose_name = 'Quản lý Chương trình Công tác'
    
    def ready(self):
        import apps.wp.signals
