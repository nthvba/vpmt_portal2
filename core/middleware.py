"""
Custom middleware for the core app
"""
from django.utils.deprecation import MiddlewareMixin
from django.contrib.contenttypes.models import ContentType
from .models import MenuItem, AuditLog


class MenuMiddleware(MiddlewareMixin):
    """
    Middleware to inject menu items into request context
    """
    
    def process_request(self, request):
        """Add menu items to request"""
        if request.user.is_authenticated:
            # Get all active menu items
            menu_items = MenuItem.objects.filter(
                is_active=True,
                parent=None
            ).prefetch_related('children')
            
            # Filter by permissions
            filtered_menu = []
            for item in menu_items:
                if item.has_permission(request.user):
                    # Filter children by permission
                    children = [child for child in item.children.filter(is_active=True) 
                               if child.has_permission(request.user)]
                    item.filtered_children = children
                    filtered_menu.append(item)
            
            request.menu_items = filtered_menu
        else:
            request.menu_items = []
class AuditLogMiddleware(MiddlewareMixin):
    """Middleware to log all actions"""
    
    def process_request(self, request):
        request.audit_log_data = {
            'ip_address': self.get_client_ip(request),
            'user_agent': request.META.get('HTTP_USER_AGENT', '')[:500]
        }
        return None
    
    def get_client_ip(self, request):
        """Get client IP address"""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip
    
    @staticmethod
    def log_action(user, action, obj, changes=None, description='', request=None):
        """Create audit log entry
        
        Args:
            user: User performing the action
            action: Action type (create, update, delete, approve, reject, view)
            obj: Object being acted upon
            changes: Dictionary of changes (optional)
            description: Text description of the action (optional)
            request: HTTP request object (optional)
        """
        try:
            content_type = ContentType.objects.get_for_model(obj)
            model_name = obj.__class__.__name__
            
            log_data = {
                'user': user,
                'action': action,
                'content_type': content_type,
                'object_id': obj.pk,
                'object_repr': str(obj)[:200],
                'model_name': model_name,
                'description': description,
                'changes': changes,
            }
            
            if request and hasattr(request, 'audit_log_data'):
                log_data['ip_address'] = request.audit_log_data.get('ip_address')
                log_data['user_agent'] = request.audit_log_data.get('user_agent')
            
            AuditLog.objects.create(**log_data)
        except Exception as e:
            # Log error but don't break the application
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Error creating audit log: {e}", exc_info=True)