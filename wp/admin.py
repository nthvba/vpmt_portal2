from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.db.models import Count
from .models import (
    WorkCategory, WorkProgram, WorkTask, TaskResult,
    ExtraProgramTask, ExtraTaskResult
)


class WorkTaskInline(admin.TabularInline):
    """Inline for work tasks in program admin"""
    model = WorkTask
    extra = 0
    fields = ('order', 'work_category', 'content', 'director', 'assignee', 'deadline')
    readonly_fields = ('order',)
    show_change_link = True


class TaskResultInline(admin.TabularInline):
    """Inline for task results in task admin"""
    model = TaskResult
    extra = 0
    fields = ('content', 'completion_status', 'completion_date', 'executor')
    readonly_fields = ('created_at', 'created_by')
    show_change_link = True


@admin.register(WorkCategory)
class WorkCategoryAdmin(admin.ModelAdmin):
    """Admin for work categories"""
    list_display = ('code', 'name', 'parent', 'level', 'order', 'is_active', 'children_count')
    list_filter = ('level', 'is_active', 'parent')
    search_fields = ('code', 'name', 'description')
    ordering = ('level', 'order', 'code')
    list_editable = ('order', 'is_active')
    
    fieldsets = (
        ('Thông tin cơ bản', {
            'fields': ('code', 'name', 'parent', 'description')
        }),
        ('Cấu hình', {
            'fields': ('order', 'is_active')
        }),
    )
    
    def children_count(self, obj):
        """Display number of children"""
        count = obj.children.count()
        if count > 0:
            url = reverse('admin:wp_workcategory_changelist') + f'?parent__id__exact={obj.id}'
            return format_html('<a href="{}">{} danh mục con</a>', url, count)
        return '-'
    children_count.short_description = 'Danh mục con'
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('parent').annotate(
            children_count=Count('children')
        )


@admin.register(WorkProgram)
class WorkProgramAdmin(admin.ModelAdmin):
    """Admin for work programs"""
    list_display = (
        'code', 'name', 'department', 'year', 'period_type_display', 
        'status_badge', 'task_count', 'created_at'
    )
    list_filter = ('year', 'period_type', 'status', 'department', 'created_at')
    search_fields = ('code', 'name', 'description')
    readonly_fields = ('created_at', 'updated_at', 'created_by', 'approved_by', 'approved_at')
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('Thông tin cơ bản', {
            'fields': ('code', 'name', 'department', 'year', 'period_type', 'description')
        }),
        ('Trạng thái', {
            'fields': ('status', 'approved_by', 'approved_at', 'rejection_reason')
        }),
        ('Thông tin hệ thống', {
            'fields': ('created_at', 'updated_at', 'created_by'),
            'classes': ('collapse',)
        }),
    )
    
    inlines = [WorkTaskInline]
    
    def period_type_display(self, obj):
        """Display period type"""
        return obj.get_period_type_display()
    period_type_display.short_description = 'Kỳ'
    
    def status_badge(self, obj):
        """Display status with color badge"""
        colors = {
            'draft': 'gray',
            'pending': 'orange',
            'approved': 'green',
            'rejected': 'red'
        }
        color = colors.get(obj.status, 'gray')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 10px; border-radius: 3px;">{}</span>',
            color,
            obj.get_status_display()
        )
    status_badge.short_description = 'Trạng thái'
    
    def task_count(self, obj):
        """Display number of tasks"""
        count = obj.tasks.count()
        if count > 0:
            url = reverse('admin:wp_worktask_changelist') + f'?work_program__id__exact={obj.id}'
            return format_html('<a href="{}">{} công việc</a>', url, count)
        return '0'
    task_count.short_description = 'Số công việc'
    
    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('department', 'created_by', 'approved_by').annotate(
            task_count=Count('tasks')
        )


@admin.register(WorkTask)
class WorkTaskAdmin(admin.ModelAdmin):
    """Admin for work tasks"""
    list_display = (
        'order', 'work_program_link', 'work_category', 'content_short', 
        'assignee', 'deadline', 'result_count', 'created_at'
    )
    list_filter = ('work_program__year', 'work_category', 'deadline', 'created_at')
    search_fields = ('content', 'work_program__name', 'assignee__username')
    readonly_fields = ('created_at', 'updated_at', 'created_by')
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('Thông tin cơ bản', {
            'fields': ('work_program', 'work_category', 'order', 'content')
        }),
        ('Phân công', {
            'fields': ('director', 'assignee', 'deadline')
        }),
        ('Thông tin hệ thống', {
            'fields': ('created_at', 'updated_at', 'created_by'),
            'classes': ('collapse',)
        }),
    )
    
    inlines = [TaskResultInline]
    
    def work_program_link(self, obj):
        """Display work program as link"""
        url = reverse('admin:wp_workprogram_change', args=[obj.work_program.id])
        return format_html('<a href="{}">{}</a>', url, obj.work_program.name)
    work_program_link.short_description = 'Chương trình'
    
    def content_short(self, obj):
        """Display shortened content"""
        if len(obj.content) > 50:
            return obj.content[:50] + '...'
        return obj.content
    content_short.short_description = 'Nội dung'
    
    def result_count(self, obj):
        """Display number of results"""
        count = obj.results.count()
        if count > 0:
            url = reverse('admin:wp_taskresult_changelist') + f'?work_task__id__exact={obj.id}'
            return format_html('<a href="{}">{} kết quả</a>', url, count)
        return '0'
    result_count.short_description = 'Kết quả'
    
    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related(
            'work_program', 'work_category', 'director', 'assignee', 'created_by'
        ).annotate(
            result_count=Count('results')
        )


@admin.register(TaskResult)
class TaskResultAdmin(admin.ModelAdmin):
    """Admin for task results"""
    list_display = (
        'work_task_link', 'content_short', 'completion_status_badge', 
        'completion_date', 'executor', 'created_at'
    )
    list_filter = ('completion_status', 'completion_date', 'created_at')
    search_fields = ('content', 'work_task__content', 'executor__username')
    readonly_fields = ('created_at', 'updated_at', 'created_by')
    date_hierarchy = 'created_at'
    filter_horizontal = ('coordinators',)
    
    fieldsets = (
        ('Thông tin cơ bản', {
            'fields': ('work_task', 'content', 'completion_status', 'completion_date')
        }),
        ('Người thực hiện', {
            'fields': ('executor', 'coordinators')
        }),
        ('Tài liệu', {
            'fields': ('attachment',)
        }),
        ('Thông tin hệ thống', {
            'fields': ('created_at', 'updated_at', 'created_by'),
            'classes': ('collapse',)
        }),
    )
    
    def work_task_link(self, obj):
        """Display work task as link"""
        url = reverse('admin:wp_worktask_change', args=[obj.work_task.id])
        return format_html('<a href="{}">{}</a>', url, obj.work_task.content[:50])
    work_task_link.short_description = 'Công việc'
    
    def content_short(self, obj):
        """Display shortened content"""
        if len(obj.content) > 50:
            return obj.content[:50] + '...'
        return obj.content
    content_short.short_description = 'Nội dung kết quả'
    
    def completion_status_badge(self, obj):
        """Display completion status with color badge"""
        colors = {
            'pending': 'gray',
            'in_progress': 'orange',
            'completed': 'green'
        }
        color = colors.get(obj.completion_status, 'gray')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 10px; border-radius: 3px;">{}</span>',
            color,
            obj.get_completion_status_display()
        )
    completion_status_badge.short_description = 'Trạng thái'
    
    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related(
            'work_task__work_program', 'executor', 'created_by'
        ).prefetch_related('coordinators')


@admin.register(ExtraProgramTask)
class ExtraProgramTaskAdmin(admin.ModelAdmin):
    """Admin for extra program tasks"""
    list_display = (
        'content_short', 'department', 'work_category', 'assignee', 
        'result_count', 'created_at'
    )
    list_filter = ('department', 'work_category', 'created_at')
    search_fields = ('content', 'department__name', 'assignee__username')
    readonly_fields = ('created_at', 'updated_at', 'created_by')
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('Thông tin cơ bản', {
            'fields': ('department', 'work_category', 'content')
        }),
        ('Phân công', {
            'fields': ('director', 'assignee')
        }),
        ('Thông tin hệ thống', {
            'fields': ('created_at', 'updated_at', 'created_by'),
            'classes': ('collapse',)
        }),
    )
    
    def content_short(self, obj):
        """Display shortened content"""
        if len(obj.content) > 50:
            return obj.content[:50] + '...'
        return obj.content
    content_short.short_description = 'Nội dung'
    
    def result_count(self, obj):
        """Display number of results"""
        count = obj.results.count()
        if count > 0:
            url = reverse('admin:wp_extrataskresult_changelist') + f'?extra_task__id__exact={obj.id}'
            return format_html('<a href="{}">{} kết quả</a>', url, count)
        return '0'
    result_count.short_description = 'Kết quả'
    
    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related(
            'department', 'work_category', 'director', 'assignee', 'created_by'
        ).annotate(
            result_count=Count('results')
        )



@admin.register(ExtraTaskResult)
class ExtraTaskResultAdmin(admin.ModelAdmin):
    """Admin for extra task results"""
    list_display = (
        'extra_task_link', 'content_short', 'completion_status_badge',
        'completion_date', 'executor', 'created_at'
    )
    list_filter = ('completion_status', 'completion_date', 'created_at')
    search_fields = ('content', 'extra_task__content', 'executor__username')
    readonly_fields = ('created_at', 'updated_at', 'created_by')
    date_hierarchy = 'created_at'
    filter_horizontal = ('coordinators',)
    
    fieldsets = (
        ('Thông tin cơ bản', {
            'fields': ('extra_task', 'content', 'completion_status', 'completion_date')
        }),
        ('Người thực hiện', {
            'fields': ('executor', 'coordinators')
        }),
        ('Tài liệu', {
            'fields': ('attachment',)
        }),
        ('Thông tin hệ thống', {
            'fields': ('created_at', 'updated_at', 'created_by'),
            'classes': ('collapse',)
        }),
    )
    
    def extra_task_link(self, obj):
        """Display extra task as link"""
        url = reverse('admin:wp_extraprogramtask_change', args=[obj.extra_task.id])
        return format_html('<a href="{}">{}</a>', url, obj.extra_task.content[:50])
    extra_task_link.short_description = 'Công việc phát sinh'
    
    def content_short(self, obj):
        """Display shortened content"""
        if len(obj.content) > 50:
            return obj.content[:50] + '...'
        return obj.content
    content_short.short_description = 'Nội dung kết quả'
    
    def completion_status_badge(self, obj):
        """Display completion status with color badge"""
        colors = {
            'pending': 'gray',
            'in_progress': 'orange',
            'completed': 'green'
        }
        color = colors.get(obj.completion_status, 'gray')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 10px; border-radius: 3px;">{}</span>',
            color,
            obj.get_completion_status_display()
        )
    completion_status_badge.short_description = 'Trạng thái'
    
    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related(
            'extra_task__department', 'executor', 'created_by'
        ).prefetch_related('coordinators')
