"""
Management command to sync users from Active Directory
"""
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.conf import settings
from django.utils import timezone
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Sync users from Active Directory to Django'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Run without making any changes',
        )
    
    def handle(self, *args, **options):
        if not settings.LDAP_ENABLED:
            self.stdout.write(self.style.ERROR('LDAP is not enabled in settings'))
            return
        
        dry_run = options['dry_run']
        
        try:
            import ldap
            from django_auth_ldap.backend import LDAPBackend
            
            self.stdout.write('Starting AD user sync...')
            
            # Initialize LDAP connection
            ldap_backend = LDAPBackend()
            
            # Connect to LDAP
            conn = ldap.initialize(settings.AUTH_LDAP_SERVER_URI)
            conn.simple_bind_s(settings.AUTH_LDAP_BIND_DN, settings.AUTH_LDAP_BIND_PASSWORD)
            
            # Search for users
            search_base = settings.AUTH_LDAP_USER_SEARCH.base_dn
            search_filter = '(objectClass=user)'
            attributes = ['sAMAccountName', 'givenName', 'sn', 'mail', 'memberOf']
            
            results = conn.search_s(search_base, ldap.SCOPE_SUBTREE, search_filter, attributes)
            
            synced_count = 0
            created_count = 0
            updated_count = 0
            
            for dn, attrs in results:
                if not attrs:
                    continue
                
                username = attrs.get('sAMAccountName', [b''])[0].decode('utf-8')
                if not username:
                    continue
                
                first_name = attrs.get('givenName', [b''])[0].decode('utf-8')
                last_name = attrs.get('sn', [b''])[0].decode('utf-8')
                email = attrs.get('mail', [b''])[0].decode('utf-8')
                
                if dry_run:
                    self.stdout.write(f'Would sync user: {username} ({first_name} {last_name})')
                else:
                    # Create or update user
                    user, created = User.objects.get_or_create(
                        username=username,
                        defaults={
                            'first_name': first_name,
                            'last_name': last_name,
                            'email': email,
                            'is_active': True,
                        }
                    )
                    
                    if created:
                        created_count += 1
                        self.stdout.write(self.style.SUCCESS(f'Created user: {username}'))
                    else:
                        # Update existing user
                        user.first_name = first_name
                        user.last_name = last_name
                        user.email = email
                        user.save()
                        updated_count += 1
                        self.stdout.write(f'Updated user: {username}')
                    
                    # Update profile
                    profile = user.profile
                    profile.is_ad_user = True
                    profile.ad_username = username
                    profile.last_ad_sync = timezone.now()
                    profile.save()
                    
                    synced_count += 1
            
            conn.unbind()
            
            if dry_run:
                self.stdout.write(self.style.WARNING(f'Dry run completed. Would sync {synced_count} users'))
            else:
                self.stdout.write(self.style.SUCCESS(
                    f'Sync completed. Created: {created_count}, Updated: {updated_count}, Total: {synced_count}'
                ))
            
        except ImportError:
            self.stdout.write(self.style.ERROR('LDAP libraries not installed'))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Error syncing users: {str(e)}'))
            logger.error(f'AD sync error: {str(e)}', exc_info=True)
