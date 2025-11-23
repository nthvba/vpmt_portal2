from rest_framework import serializers
from ..models import (
    WorkCategory, WorkProgram, WorkTask, TaskResult,
    ExtraProgramTask, ExtraTaskResult
)
from core.models import Department, Employee


class WorkCategorySerializer(serializers.ModelSerializer):
    parent_name = serializers.CharField(source='parent.name', read_only=True)
    children_count = serializers.SerializerMethodField()
    
    class Meta:
        model = WorkCategory
        fields = [
            'id', 'code', 'name', 'parent', 'parent_name', 
            'level', 'description', 'order', 'is_active',
            'children_count', 'created_at', 'updated_at'
        ]
        read_only_fields = ['level', 'created_at', 'updated_at']
    
    def get_children_count(self, obj):
        return obj.children.count()


class WorkCategoryTreeSerializer(serializers.ModelSerializer):
    children = serializers.SerializerMethodField()
    
    class Meta:
        model = WorkCategory
        fields = ['id', 'code', 'name', 'level', 'children']
    
    def get_children(self, obj):
        children = obj.children.filter(is_active=True)
        return WorkCategoryTreeSerializer(children, many=True).data


class WorkProgramListSerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(source='department.name', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    period_display = serializers.SerializerMethodField()
    total_tasks = serializers.SerializerMethodField()
    completion_rate = serializers.SerializerMethodField()
    
    class Meta:
        model = WorkProgram
        fields = [
            'id', 'code', 'name', 'department', 'department_name',
            'period_type', 'year', 'month', 'quarter', 'period_display',
            'status', 'status_display', 'total_tasks', 'completion_rate',
            'created_at'
        ]
    
    def get_period_display(self, obj):
        if obj.period_type == 'month':
            return f"Tháng {obj.month}/{obj.year}"
        elif obj.period_type == 'quarter':
            return f"Quý {obj.quarter}/{obj.year}"
        return f"Năm {obj.year}"
    
    def get_total_tasks(self, obj):
        return obj.get_total_tasks()
    
    def get_completion_rate(self, obj):
        return obj.get_completion_rate()


class WorkProgramDetailSerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(source='department.name', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    approved_by_name = serializers.CharField(source='approved_by.get_full_name', read_only=True)
    tasks = serializers.SerializerMethodField()
    statistics = serializers.SerializerMethodField()
    
    class Meta:
        model = WorkProgram
        fields = [
            'id', 'code', 'name', 'department', 'department_name',
            'period_type', 'year', 'month', 'quarter', 'description',
            'status', 'status_display', 'created_by', 'created_by_name',
            'approved_by', 'approved_by_name', 'approved_at', 'approval_note',
            'tasks', 'statistics', 'created_at', 'updated_at'
        ]
    
    def get_tasks(self, obj):
        tasks = obj.tasks.select_related('work_category', 'director', 'assignee')
        return WorkTaskSerializer(tasks, many=True).data
    
    def get_statistics(self, obj):
        return {
            'total_tasks': obj.get_total_tasks(),
            'completed_tasks': obj.get_completed_tasks(),
            'completion_rate': obj.get_completion_rate()
        }


class WorkProgramCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = WorkProgram
        fields = [
            'code', 'name', 'department', 'period_type', 
            'year', 'month', 'quarter', 'description'
        ]
    
    def validate(self, data):
        # Validate period fields
        period_type = data.get('period_type')
        if period_type == 'month' and not data.get('month'):
            raise serializers.ValidationError("Tháng là bắt buộc khi loại kỳ là 'month'")
        if period_type == 'quarter' and not data.get('quarter'):
            raise serializers.ValidationError("Quý là bắt buộc khi loại kỳ là 'quarter'")
        return data


class WorkTaskSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source='work_category.name', read_only=True)
    director_name = serializers.CharField(source='director.full_name', read_only=True)
    assignee_name = serializers.CharField(source='assignee.full_name', read_only=True)
    is_overdue = serializers.SerializerMethodField()
    latest_result = serializers.SerializerMethodField()
    
    class Meta:
        model = WorkTask
        fields = [
            'id', 'work_program', 'work_category', 'category_name',
            'content', 'director', 'director_name', 'assignee', 'assignee_name',
            'deadline', 'order', 'notes', 'is_overdue', 'latest_result',
            'created_at', 'updated_at'
        ]
    
    def get_is_overdue(self, obj):
        return obj.is_overdue()
    
    def get_latest_result(self, obj):
        result = obj.results.order_by('-created_at').first()
        if result:
            return {
                'id': result.id,
                'content': result.content,
                'completion_status': result.completion_status,
                'completion_date': result.completion_date
            }
        return None


class TaskResultSerializer(serializers.ModelSerializer):
    executor_name = serializers.CharField(source='executor.full_name', read_only=True)
    coordinators_names = serializers.SerializerMethodField()
    completion_status_display = serializers.CharField(source='get_completion_status_display', read_only=True)
    
    class Meta:
        model = TaskResult
        fields = [
            'id', 'work_task', 'content', 'executor', 'executor_name',
            'coordinators', 'coordinators_names', 'completion_date',
            'completion_status', 'completion_status_display',
            'attachments', 'notes', 'created_at', 'updated_at'
        ]
    
    def get_coordinators_names(self, obj):
        return [c.full_name for c in obj.coordinators.all()]


class ExtraProgramTaskSerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(source='department.name', read_only=True)
    category_name = serializers.CharField(source='work_category.name', read_only=True)
    director_name = serializers.CharField(source='director.full_name', read_only=True)
    assignee_name = serializers.CharField(source='assignee.full_name', read_only=True)
    is_overdue = serializers.SerializerMethodField()
    
    class Meta:
        model = ExtraProgramTask
        fields = [
            'id', 'department', 'department_name', 'work_category', 'category_name',
            'content', 'director', 'director_name', 'assignee', 'assignee_name',
            'year', 'month', 'quarter', 'deadline', 'order', 'notes',
            'is_overdue', 'created_at', 'updated_at'
        ]
    
    def get_is_overdue(self, obj):
        return obj.is_overdue()


class DashboardStatsSerializer(serializers.Serializer):
    total_programs = serializers.IntegerField()
    total_tasks = serializers.IntegerField()
    completed_tasks = serializers.IntegerField()
    overdue_tasks = serializers.IntegerField()
    completion_rate = serializers.FloatField()
    programs_by_status = serializers.DictField()
    tasks_by_category = serializers.ListField()
    recent_programs = WorkProgramListSerializer(many=True)
