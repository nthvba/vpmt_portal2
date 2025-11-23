from django.contrib import admin
from .models import (
    Department, Position, Employee, LeaveType, 
    LeaveRequest, EmployeeDocument, LeaveBalance
)


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ['code', 'name', 'parent', 'manager', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['code', 'name']
    raw_id_fields = ['parent', 'manager', 'created_by']


@admin.register(Position)
class PositionAdmin(admin.ModelAdmin):
    list_display = ['code', 'name', 'level', 'is_active', 'created_at']
    list_filter = ['is_active', 'level', 'created_at']
    search_fields = ['code', 'name']


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = [
        'employee_code', 'full_name', 'department', 
        'position', 'join_date', 'is_active'
    ]
    list_filter = ['is_active', 'department', 'position', 'gender']
    search_fields = ['employee_code', 'full_name', 'phone', 'personal_email']
    raw_id_fields = ['user', 'created_by']
    date_hierarchy = 'join_date'


@admin.register(LeaveType)
class LeaveTypeAdmin(admin.ModelAdmin):
    list_display = ['code', 'name', 'is_paid', 'max_days_per_year', 'is_active']
    list_filter = ['is_paid', 'requires_approval', 'is_active']
    search_fields = ['code', 'name']


@admin.register(LeaveRequest)
class LeaveRequestAdmin(admin.ModelAdmin):
    list_display = [
        'employee', 'leave_type', 'start_date', 
        'end_date', 'total_days', 'status', 'created_at'
    ]
    list_filter = ['status', 'leave_type', 'start_date']
    search_fields = ['employee__full_name', 'reason']
    raw_id_fields = ['employee', 'approved_by', 'created_by']
    date_hierarchy = 'start_date'


@admin.register(EmployeeDocument)
class EmployeeDocumentAdmin(admin.ModelAdmin):
    list_display = [
        'employee', 'document_type', 'title', 
        'issue_date', 'expiry_date', 'created_at'
    ]
    list_filter = ['document_type', 'issue_date']
    search_fields = ['employee__full_name', 'title']
    raw_id_fields = ['employee', 'created_by']

@admin.register(LeaveBalance)
class LeaveBalanceAdmin(admin.ModelAdmin):
    list_display = ['employee', 'year', 'total_days', 'used_days', 'remaining_days', 'carried_over']
    list_filter = ['year', 'employee__department']
    search_fields = ['employee__first_name', 'employee__last_name', 'employee__employee_id']
    readonly_fields = ['remaining_days', 'created_at', 'updated_at']
    
    fieldsets = (
        ('Thông tin cơ bản', {
            'fields': ('employee', 'year')
        }),
        ('Số ngày phép', {
            'fields': ('total_days', 'used_days', 'remaining_days', 'carried_over')
        }),
        ('Ghi chú', {
            'fields': ('notes',)
        }),
        ('Thông tin hệ thống', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        # Tự động cập nhật số ngày đã sử dụng
        obj.update_used_days()