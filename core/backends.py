"""
Custom authentication backend supporting both Django and LDAP/AD authentication
"""
from django.contrib.auth.backends import ModelBackend
from django.contrib.auth.models import User
from django.conf import settings
from django.utils import timezone
import logging

logger = logging.getLogger(__name__)


class DualAuthBackend(ModelBackend):
    """
    Custom authentication backend that supports both:
    1. Django native authentication
    2. LDAP/Active Directory authentication
    """
    
    def authenticate(self, request, username=None, password=None, auth_type='django', **kwargs):
        """
        Authenticate user with either Django or LDAP
        
        Args:
            request: HTTP request object
            username: Username
            password: Password
            auth_type: 'django' or 'ldap'
        """
        if not username or not password:
            return None
        
        if auth_type == 'ldap' and settings.LDAP_ENABLED:
            return self._authenticate_ldap(username, password)
        else:
            return self._authenticate_django(username, password)
    
    def _authenticate_django(self, username, password):
        """Authenticate using Django's default authentication"""
        try:
            user = User.objects.get(username=username)
            if user.check_password(password):
                logger.info(f"Django authentication successful for user: {username}")
                return user
        except User.DoesNotExist:
            logger.warning(f"Django authentication failed - user not found: {username}")
            return None
        
        logger.warning(f"Django authentication failed - invalid password for user: {username}")
        return None
    
    def _authenticate_ldap(self, username, password):
        """Authenticate using LDAP/Active Directory"""
        if not settings.LDAP_ENABLED:
            logger.warning("LDAP authentication attempted but LDAP is not enabled")
            return None
        
        try:
            import ldap
            from django_auth_ldap.backend import LDAPBackend
            
            ldap_backend = LDAPBackend()
            user = ldap_backend.authenticate(request=None, username=username, password=password)
            
            if user:
                # Sync user from AD to Django
                self._sync_user_from_ad(user, username)
                logger.info(f"LDAP authentication successful for user: {username}")
                return user
            else:
                logger.warning(f"LDAP authentication failed for user: {username}")
                return None
                
        except ImportError:
            logger.error("LDAP libraries not installed. Install python-ldap and django-auth-ldap")
            return None
        except Exception as e:
            logger.error(f"LDAP authentication error for user {username}: {str(e)}")
            return None
    
    def _sync_user_from_ad(self, user, ad_username):
        """
        Sync user information from Active Directory to Django
        
        Args:
            user: Django User object
            ad_username: Active Directory username
        """
        try:
            profile = user.profile
            profile.is_ad_user = True
            profile.ad_username = ad_username
            profile.last_ad_sync = timezone.now()
            profile.save()
            
            logger.info(f"User profile synced from AD: {ad_username}")
        except Exception as e:
            logger.error(f"Error syncing user from AD: {str(e)}")
