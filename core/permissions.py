"""
Custom permissions for the core app
"""
from rest_framework import permissions


class IsAdminOrReadOnly(permissions.BasePermission):
    """
    Custom permission to only allow admins to edit objects.
    """
    
    def has_permission(self, request, view):
        # Read permissions are allowed to any authenticated user
        if request.method in permissions.SAFE_METHODS:
            return request.user and request.user.is_authenticated
        
        # Write permissions are only allowed to admin users
        return request.user and request.user.is_staff


class IsOwnerOrAdmin(permissions.BasePermission):
    """
    Custom permission to only allow owners of an object or admins to edit it.
    """
    
    def has_object_permission(self, request, view, obj):
        # Read permissions are allowed to any authenticated user
        if request.method in permissions.SAFE_METHODS:
            return True
        
        # Write permissions are only allowed to the owner or admin
        if hasattr(obj, 'user'):
            return obj.user == request.user or request.user.is_staff
        
        return request.user.is_staff


class CanManageUsers(permissions.BasePermission):
    """
    Permission to manage users
    """
    
    def has_permission(self, request, view):
        return request.user and (
            request.user.is_staff or 
            request.user.has_perm('auth.change_user')
        )


class CanManageGroups(permissions.BasePermission):
    """
    Permission to manage groups
    """
    
    def has_permission(self, request, view):
        return request.user and (
            request.user.is_staff or 
            request.user.has_perm('auth.change_group')
        )
