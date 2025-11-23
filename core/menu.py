"""
Menu registration system
This file is automatically loaded when the app is ready
"""
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from .models import MenuItem


def register_core_menus():
    """Register default core menus"""
    
    # Get or create permissions
    user_ct = ContentType.objects.get_for_model(Permission)
    
    # System Administration parent menu
    admin_menu, created = MenuItem.objects.get_or_create(
        title='Quản trị hệ thống',
        defaults={
            'url': '#',
            'icon': 'bi-gear-fill',
            'order': 1,
            'is_active': True,
        }
    )
    
    # Dashboard
    MenuItem.objects.get_or_create(
        title='Dashboard',
        parent=admin_menu,
        defaults={
            'url': '/dashboard/',
            'icon': 'bi-speedometer2',
            'order': 1,
            'is_active': True,
        }
    )
    
    # Users
    MenuItem.objects.get_or_create(
        title='Quản lý người dùng',
        parent=admin_menu,
        defaults={
            'url': '/users/',
            'icon': 'bi-people-fill',
            'order': 2,
            'is_active': True,
        }
    )
    
    # Groups
    MenuItem.objects.get_or_create(
        title='Quản lý nhóm',
        parent=admin_menu,
        defaults={
            'url': '/groups/',
            'icon': 'bi-collection-fill',
            'order': 3,
            'is_active': True,
        }
    )
    
    # Permissions
    MenuItem.objects.get_or_create(
        title='Quản lý quyền',
        parent=admin_menu,
        defaults={
            'url': '/permissions/',
            'icon': 'bi-shield-lock-fill',
            'order': 4,
            'is_active': True,
        }
    )


# Auto-register menus when module is imported
try:
    register_core_menus()
except Exception:
    # Ignore errors during migrations
    pass
    