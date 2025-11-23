"""
Admin configuration for core app
"""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from django.utils.html import format_html
from .models import UserProfile, AuditLog, MenuItem, SystemSetting


class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    verbose_name_plural = 'Profile'
    fk_name = 'user'


class CustomUserAdmin(BaseUserAdmin):
    inlines = (UserProfileInline,)
    list_display = ('username', 'email', 'first_name', 'last_name', 'is_staff', 'is_active', 'get_department')
    list_filter = ('is_staff', 'is_active', 'profile__is_ad_user', 'groups')
    search_fields = ('username', 'first_name', 'last_name', 'email', 'profile__department')
    
    def get_department(self, obj):
        return obj.profile.department if hasattr(obj, 'profile') else ''
    get_department.short_description = 'Department'
    
    def get_inline_instances(self, request, obj=None):
        if not obj:
            return list()
        return super(CustomUserAdmin, self).get_inline_instances(request, obj)


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ['timestamp', 'user', 'action_badge', 'model_name', 'object_repr', 'ip_address']
    list_filter = ['action', 'model_name', 'timestamp', 'user']
    search_fields = ['user__username', 'object_repr', 'ip_address', 'model_name', 'description']
    readonly_fields = ['user', 'action', 'content_type', 'object_id', 'object_repr', 
                       'model_name', 'description', 'changes_formatted', 'ip_address', 
                       'user_agent', 'timestamp']
    date_hierarchy = 'timestamp'
    
    fieldsets = (
        ('Thông tin cơ bản', {
            'fields': ('user', 'action', 'timestamp')
        }),
        ('Đối tượng', {
            'fields': ('content_type', 'model_name', 'object_id', 'object_repr')
        }),
        ('Mô tả', {
            'fields': ('description',)
        }),
        ('Chi tiết thay đổi', {
            'fields': ('changes_formatted',)
        }),
        ('Thông tin kỹ thuật', {
            'fields': ('ip_address', 'user_agent'),
            'classes': ('collapse',)
        }),
    )
    
    def action_badge(self, obj):
        colors = {
            'create': 'success',
            'update': 'warning',
            'delete': 'danger',
            'approve': 'info',
            'reject': 'secondary',
            'view': 'primary'
        }
        color = colors.get(obj.action, 'primary')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 10px; border-radius: 3px;">{}</span>',
            f'var(--bs-{color})',
            obj.get_action_display()
        )
    action_badge.short_description = 'Hành động'
    
    def changes_formatted(self, obj):
        if obj.changes:
            try:
                formatted = json.dumps(obj.changes, indent=2, ensure_ascii=False)
                return format_html('<pre style="background: #f5f5f5; padding: 10px;">{}</pre>', formatted)
            except:
                return obj.changes
        return '-'
    changes_formatted.short_description = 'Thay đổi'
    
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False
    
    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser


@admin.register(SystemSetting)
class SystemSettingAdmin(admin.ModelAdmin):
    list_display = ['key', 'value_preview', 'is_active', 'updated_at']
    list_filter = ['is_active', 'updated_at']
    search_fields = ['key', 'value', 'description']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Thông tin', {
            'fields': ('key', 'value', 'description')
        }),
        ('Trạng thái', {
            'fields': ('is_active', 'created_at', 'updated_at')
        }),
    )
    
    def value_preview(self, obj):
        if len(obj.value) > 50:
            return obj.value[:50] + '...'
        return obj.value
    value_preview.short_description = 'Giá trị'

@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    list_display = ('title', 'parent', 'url', 'icon', 'order', 'is_active')
    list_filter = ('is_active', 'parent')
    search_fields = ('title', 'url')
    ordering = ('order', 'title')


# Re-register UserAdmin
admin.site.unregister(User)
admin.site.register(User, CustomUserAdmin)
