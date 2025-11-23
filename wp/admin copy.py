from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.db.models import Count, Q
from .models import (
    WorkCategory, WorkProgram, WorkTask, TaskResult,
    ExtraProgramTask, ExtraTaskResult
)


@admin.register(WorkCategory)
class WorkCategoryAdmin(admin.ModelAdmin):
    list_display = ['code', 'name', 'parent', 'level', 'order', 'is_active', 'children_count']
    list_filter = ['level', 'is_active', 'parent']
    search_fields = ['code', 'name', 'description']
    ordering = ['level', 'order', 'code']
    list_editable = ['order', 'is_active']
    
    fieldsets = (
        ('Thông tin cơ bản', {
            'fields': ('code', 'name', 'parent', 'description')
        }),
        ('Cấu hình', {
            'fields': ('order', 'is_active')
        }),
    )
    
    def children_count(self, obj):
        return obj.children.count()
    children_count.short_description = 'Số danh mục con'
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.annotate(
            _children_count=Count('children')
        )


class WorkTaskInline(admin.TabularInline):
    model = WorkTask
    extra = 0
    fields = ['work_category', 'content', 'director', 'assignee', 'deadline', 'order']
    autocomplete_fields = ['work_category', 'director', 'assignee']
    ordering = ['order']


@admin.register(WorkProgram)
class WorkProgramAdmin(admin.ModelAdmin):
    list_display = [
        'code', 'name', 'department', 'period_display', 
        'status_badge', 'task_count', 'completion_rate_display', 'created_at'
    ]
    list_filter = ['status', 'period_type', 'year', 'department', 'created_at']
    search_fields = ['code', 'name', 'description']
    readonly_fields = ['code', 'created_by', 'created_at', 'updated_at', 'approved_by', 'approved_at']
    autocomplete_fields = ['department']
    date_hierarchy = 'created_at'
    inlines = [WorkTaskInline]
    
    fieldsets = (
        ('Thông tin cơ bản', {
            'fields': ('code', 'name', 'department', 'description')
        }),
        ('Thời gian', {
            'fields': ('period_type', 'year', 'month', 'quarter')
        }),
        ('Trạng thái', {
            'fields': ('status', 'approval_note', 'approved_by', 'approved_at')
        }),
        ('Thông tin hệ thống', {
            'fields': ('created_by', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def period_display(self, obj):
        return obj.get_period_display()
    period_display.short_description = 'Kỳ'
    
    def status_badge(self, obj):
        colors = {
            'draft': 'secondary',
            'pending': 'warning',
            'approved': 'success',
            'rejected': 'danger'
        }
        return format_html(
            '<span class="badge badge-{}">{}</span>',
            colors.get(obj.status, 'secondary'),
            obj.get_status_display()
        )
    status_badge.short_description = 'Trạng thái'
    
    def task_count(self, obj):
        return obj.tasks.count()
    task_count.short_description = 'Số công việc'
    
    def completion_rate_display(self, obj):
        rate = obj.get_completion_rate()
        if rate >= 80:
            color = 'success'
        elif rate >= 50:
            color = 'warning'
        else:
            color = 'danger'
        return format_html(
            '<span class="badge badge-{}">{:.1f}%</span>',
            color, rate
        )
    completion_rate_display.short_description = 'Tỷ lệ hoàn thành'
    
    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('department', 'created_by', 'approved_by')


class TaskResultInline(admin.TabularInline):
    model = TaskResult
    extra = 0
    fields = ['content', 'completion_status', 'completion_date', 'executor']
    readonly_fields = ['created_by', 'created_at']
    autocomplete_fields = ['executor']


@admin.register(WorkTask)
class WorkTaskAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'work_program', 'work_category_display', 'content_short',
        'director', 'assignee', 'deadline', 'status_display', 'is_overdue_display'
    ]
    list_filter = ['work_program__year', 'work_program__department', 'work_category', 'deadline']
    search_fields = ['content', 'notes', 'work_program__name', 'work_program__code']
    readonly_fields = ['created_by', 'created_at', 'updated_at']
    autocomplete_fields = ['work_program', 'work_category', 'director', 'assignee']
    date_hierarchy = 'deadline'
    inlines = [TaskResultInline]
    
    fieldsets = (
        ('Thông tin cơ bản', {
            'fields': ('work_program', 'work_category', 'content')
        }),
        ('Phân công', {
            'fields': ('director', 'assignee', 'deadline')
        }),
        ('Thông tin bổ sung', {
            'fields': ('order', 'notes')
        }),
        ('Thông tin hệ thống', {
            'fields': ('created_by', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def work_category_display(self, obj):
        return f"{obj.work_category.code} - {obj.work_category.name}"
    work_category_display.short_description = 'Danh mục'
    
    def content_short(self, obj):
        return obj.content[:50] + '...' if len(obj.content) > 50 else obj.content
    content_short.short_description = 'Nội dung'
    
    def status_display(self, obj):
        latest_result = obj.results.order_by('-created_at').first()
        if latest_result:
            colors = {
                'completed': 'success',
                'in_progress': 'warning',
                'pending': 'info'
            }
            return format_html(
                '<span class="badge badge-{}">{}</span>',
                colors.get(latest_result.completion_status, 'secondary'),
                latest_result.get_completion_status_display()
            )
        return format_html('<span class="badge badge-secondary">Chưa thực hiện</span>')
    status_display.short_description = 'Trạng thái'
    
    def is_overdue_display(self, obj):
        if obj.is_overdue():
            return format_html('<span class="badge badge-danger">Quá hạn</span>')
        return format_html('<span class="badge badge-success">Đúng hạn</span>')
    is_overdue_display.short_description = 'Hạn'
    
    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related(
            'work_program', 'work_category', 'director', 'assignee', 'created_by'
        ).prefetch_related('results')


@admin.register(TaskResult)
class TaskResultAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'work_task_display', 'executor', 'completion_status_badge',
        'completion_date', 'created_at'
    ]
    list_filter = ['completion_status', 'completion_date', 'created_at']
    search_fields = ['content', 'work_task__content']
    readonly_fields = ['created_by', 'created_at', 'updated_at']
    autocomplete_fields = ['work_task', 'executor', 'coordinators']
    date_hierarchy = 'completion_date'
    
    fieldsets = (
        ('Thông tin cơ bản', {
            'fields': ('work_task', 'content', 'attachment')
        }),
        ('Trạng thái', {
            'fields': ('completion_status', 'completion_date')
        }),
        ('Người thực hiện', {
            'fields': ('executor', 'coordinators')
        }),
        ('Thông tin hệ thống', {
            'fields': ('created_by', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def work_task_display(self, obj):
        return obj.work_task.content[:50] + '...' if len(obj.work_task.content) > 50 else obj.work_task.content
    work_task_display.short_description = 'Công việc'
    
    def completion_status_badge(self, obj):
        colors = {
            'completed': 'success',
            'in_progress': 'warning',
            'pending': 'info'
        }
        return format_html(
            '<span class="badge badge-{}">{}</span>',
            colors.get(obj.completion_status, 'secondary'),
            obj.get_completion_status_display()
        )
    completion_status_badge.short_description = 'Trạng thái'
    
    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('work_task', 'executor', 'created_by')


class ExtraTaskResultInline(admin.TabularInline):
    model = ExtraTaskResult
    extra = 0
    fields = ['content', 'completion_status', 'completion_date', 'executor']
    readonly_fields = ['created_by', 'created_at']
    autocomplete_fields = ['executor']


@admin.register(ExtraProgramTask)
class ExtraProgramTaskAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'department', 'work_category_display', 'content_short',
        'director', 'assignee', 'period_display', 'status_display'
    ]
    list_filter = ['year', 'month', 'quarter', 'department', 'work_category']
    search_fields = ['content', 'notes']
    readonly_fields = ['created_by', 'created_at', 'updated_at']
    autocomplete_fields = ['department', 'work_category', 'director', 'assignee']
    date_hierarchy = 'created_at'
    inlines = [ExtraTaskResultInline]
    
    fieldsets = (
        ('Thông tin cơ bản', {
            'fields': ('department', 'work_category', 'content')
        }),
        ('Thời gian', {
            'fields': ('year', 'month', 'quarter')
        }),
        ('Phân công', {
            'fields': ('director', 'assignee')
        }),
        ('Thông tin bổ sung', {
            'fields': ('order', 'notes')
        }),
        ('Thông tin hệ thống', {
            'fields': ('created_by', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def work_category_display(self, obj):
        return f"{obj.work_category.code} - {obj.work_category.name}"
    work_category_display.short_description = 'Danh mục'
    
    def content_short(self, obj):
        return obj.content[:50] + '...' if len(obj.content) > 50 else obj.content
    content_short.short_description = 'Nội dung'
    
    def period_display(self, obj):
        if obj.month:
            return f"Tháng {obj.month}/{obj.year}"
        elif obj.quarter:
            return f"Quý {obj.quarter}/{obj.year}"
        return str(obj.year)
    period_display.short_description = 'Kỳ'
    
    def status_display(self, obj):
        latest_result = obj.results.order_by('-created_at').first()
        if latest_result:
            colors = {
                'completed': 'success',
                'in_progress': 'warning',
                'pending': 'info'
            }
            return format_html(
                '<span class="badge badge-{}">{}</span>',
                colors.get(latest_result.completion_status, 'secondary'),
                latest_result.get_completion_status_display()
            )
        return format_html('<span class="badge badge-secondary">Chưa thực hiện</span>')
    status_display.short_description = 'Trạng thái'
    
    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related(
            'department', 'work_category', 'director', 'assignee', 'created_by'
        ).prefetch_related('results')


@admin.register(ExtraTaskResult)
class ExtraTaskResultAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'extra_task_display', 'executor', 'completion_status_badge',
        'completion_date', 'created_at'
    ]
    list_filter = ['completion_status', 'completion_date', 'created_at']
    search_fields = ['content', 'extra_task__content']
    readonly_fields = ['created_by', 'created_at', 'updated_at']
    autocomplete_fields = ['extra_task', 'executor', 'coordinators']
    date_hierarchy = 'completion_date'
    
    fieldsets = (
        ('Thông tin cơ bản', {
            'fields': ('extra_task', 'content', 'attachment')
        }),
        ('Trạng thái', {
            'fields': ('completion_status', 'completion_date')
        }),
        ('Người thực hiện', {
            'fields': ('executor', 'coordinators')
        }),
        ('Thông tin hệ thống', {
            'fields': ('created_by', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def extra_task_display(self, obj):
        return obj.extra_task.content[:50] + '...' if len(obj.extra_task.content) > 50 else obj.extra_task.content
    extra_task_display.short_description = 'Công việc'
    
    def completion_status_badge(self, obj):
        colors = {
            'completed': 'success',
            'in_progress': 'warning',
            'pending': 'info'
        }
        return format_html(
            '<span class="badge badge-{}">{}</span>',
            colors.get(obj.completion_status, 'secondary'),
            obj.get_completion_status_display()
        )
    completion_status_badge.short_description = 'Trạng thái'
    
    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('extra_task', 'executor', 'created_by')


# Customize admin site
#admin.site.site_header = "Quản trị Hệ thống Đảng"
#admin.site.site_title = "Quản trị"
#admin.site.index_title = "Chào mừng đến với Hệ thống Quản lý Đảng"
