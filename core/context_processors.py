"""
Context processors for core app
"""
from django.conf import settings


def site_settings(request):
    """
    Add site settings to template context
    """
    return {
        'SITE_NAME': settings.SITE_NAME,
        'SITE_DESCRIPTION': settings.SITE_DESCRIPTION,
        'menu_items': getattr(request, 'menu_items', []),
    }
