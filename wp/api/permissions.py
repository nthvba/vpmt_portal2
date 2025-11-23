from rest_framework import permissions


class IsOwnerOrReadOnly(permissions.BasePermission):
    """
    Custom permission to only allow owners of an object to edit it.
    """
    
    def has_object_permission(self, request, view, obj):
        # Read permissions are allowed to any request
        if request.method in permissions.SAFE_METHODS:
            return True
        
        # Write permissions are only allowed to the owner
        return obj.created_by == request.user


class CanApproveProgram(permissions.BasePermission):
    """
    Custom permission for program approval
    """
    
    def has_permission(self, request, view):
        # Check if user has permission to approve programs
        return request.user.has_perm('wp.can_approve_program')


class IsDepartmentManager(permissions.BasePermission):
    """
    Custom permission for department managers
    """
    
    def has_permission(self, request, view):
        # Check if user is a department manager
        return hasattr(request.user, 'employee') and \
               request.user.employee.position and \
               'trưởng' in request.user.employee.position.name.lower()
