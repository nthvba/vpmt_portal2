from django.db import models
from django.contrib.auth.models import User, Group, Permission
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.contenttypes.models import ContentType
from django.contrib.contenttypes.fields import GenericForeignKey

class UserProfile(models.Model):
    """Extended user profile"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    phone = models.CharField(max_length=20, blank=True, null=True)
    department = models.CharField(max_length=100, blank=True, null=True)
    position = models.CharField(max_length=100, blank=True, null=True)
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    is_ad_user = models.BooleanField(default=False, help_text="User synced from Active Directory")
    ad_username = models.CharField(max_length=255, blank=True, null=True, help_text="AD sAMAccountName")
    last_ad_sync = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'User Profile'
        verbose_name_plural = 'User Profiles'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username}'s profile"


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    """Automatically create user profile when user is created"""
    if created:
        UserProfile.objects.create(user=instance)


@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    """Save user profile when user is saved"""
    if hasattr(instance, 'profile'):
        instance.profile.save()


class AuditLog(models.Model):
    """Model to track all changes in the system"""
    
    ACTION_CHOICES = [
        ('create', 'Tạo mới'),
        ('update', 'Cập nhật'),
        ('delete', 'Xóa'),
        ('view', 'Xem'),
        ('approve', 'Phê duyệt'),
        ('reject', 'Từ chối'),
        ('login', 'Đăng nhập'),
        ('logout', 'Đăng xuất'),
    ]
    
    user = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True,
        blank=True,
        verbose_name='Người thực hiện'
    )
    action = models.CharField(
        max_length=20, 
        choices=ACTION_CHOICES,
        verbose_name='Hành động'
    )
    content_type = models.ForeignKey(
        ContentType, 
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        verbose_name='Loại đối tượng'
    )
    object_id = models.PositiveIntegerField(
        null=True, 
        blank=True, 
        verbose_name='ID đối tượng'
    )
    object_repr = models.CharField(
        max_length=200,
        null=True,
        blank=True,
        verbose_name='Đại diện đối tượng'
    )
    model_name = models.CharField(
        max_length=100,
        blank=True,
        verbose_name='Tên model'
    )
    description = models.TextField(
        blank=True,
        verbose_name='Mô tả'
    )
    content_object = GenericForeignKey('content_type', 'object_id')
    
    changes = models.JSONField(
        null=True, 
        blank=True,
        verbose_name='Thay đổi'
    )
    ip_address = models.GenericIPAddressField(
        null=True, 
        blank=True,
        verbose_name='Địa chỉ IP'
    )
    user_agent = models.TextField(
        null=True, 
        blank=True,
        verbose_name='User Agent'
    )
    timestamp = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Thời gian'
    )
    
    class Meta:
        db_table = 'core_audit_log'
        verbose_name = 'Nhật ký hệ thống'
        verbose_name_plural = 'Nhật ký hệ thống'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['-timestamp']),
            models.Index(fields=['user', '-timestamp']),
            models.Index(fields=['content_type', 'object_id']),
            models.Index(fields=['model_name']),
             models.Index(fields=['action']),
        ]
    
    def __str__(self):
        return f"{self.user} - {self.get_action_display()} - {self.timestamp}"

class MenuItem(models.Model):
    """Dynamic menu items for sidebar"""
    title = models.CharField(max_length=100)
    url = models.CharField(max_length=255, blank=True, null=True)
    icon = models.CharField(max_length=50, default='bi-circle')
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='children')
    order = models.IntegerField(default=0)
    permission = models.ForeignKey(Permission, on_delete=models.SET_NULL, null=True, blank=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        verbose_name = 'Menu Item'
        verbose_name_plural = 'Menu Items'
        ordering = ['order', 'title']
    
    def __str__(self):
        return self.title
    
    def has_permission(self, user):
        """Check if user has permission to view this menu item"""
        if not self.permission:
            return True
        return user.has_perm(f"{self.permission.content_type.app_label}.{self.permission.codename}")

class SystemSetting(models.Model):
    """Model to store system settings"""
    
    key = models.CharField(
        max_length=100, 
        unique=True,
        verbose_name='Khóa'
    )
    value = models.TextField(verbose_name='Giá trị')
    description = models.TextField(
        blank=True,
        verbose_name='Mô tả'
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name='Kích hoạt'
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Ngày tạo'
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='Ngày cập nhật'
    )
    
    class Meta:
        db_table = 'core_system_setting'
        verbose_name = 'Cài đặt hệ thống'
        verbose_name_plural = 'Cài đặt hệ thống'
        ordering = ['key']
    
    def __str__(self):
        return self.key