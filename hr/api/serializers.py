from rest_framework import serializers
from ..models import Employee, Department, Position, LeaveType, LeaveRequest


class DepartmentSerializer(serializers.ModelSerializer):
    employee_count = serializers.IntegerField(read_only=True)
    parent_name = serializers.CharField(source='parent.name', read_only=True)
    manager_name = serializers.CharField(source='manager.full_name', read_only=True)
    
    class Meta:
        model = Department
        fields = [
            'id', 'code', 'name', 'parent', 'parent_name',
            'manager', 'manager_name', 'phone', 'email',
            'address', 'description', 'is_active', 'employee_count'
        ]


class PositionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Position
        fields = ['id', 'code', 'name', 'level', 'description', 'is_active']


class EmployeeSerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(source='department.name', read_only=True)
    position_name = serializers.CharField(source='position.name', read_only=True)
    age = serializers.IntegerField(source='get_age', read_only=True)
    working_years = serializers.FloatField(source='get_working_years', read_only=True)
    
    class Meta:
        model = Employee
        fields = [
            'id', 'employee_code', 'full_name', 'gender', 'date_of_birth',
            'age', 'phone', 'personal_email', 'department', 'department_name',
            'position', 'position_name', 'join_date', 'working_years',
            'is_active', 'avatar'
        ]


class LeaveTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = LeaveType
        fields = [
            'id', 'code', 'name', 'description', 'color',
            'is_paid', 'requires_approval', 'max_days_per_year',
            'is_active'
        ]


class LeaveRequestSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source='employee.full_name', read_only=True)
    leave_type_name = serializers.CharField(source='leave_type.name', read_only=True)
    approved_by_name = serializers.CharField(source='approved_by.get_full_name', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    
    class Meta:
        model = LeaveRequest
        fields = [
            'id', 'employee', 'employee_name', 'leave_type', 'leave_type_name',
            'start_date', 'end_date', 'total_days', 'reason', 'status',
            'status_display', 'approved_by', 'approved_by_name', 'approved_at',
            'approval_note', 'attachment', 'created_at'
        ]
