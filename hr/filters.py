import django_filters
from .models import Employee, LeaveRequest, Department, Position, LeaveType


class EmployeeFilter(django_filters.FilterSet):
    search = django_filters.CharFilter(method='filter_search', label='Tìm kiếm')
    department = django_filters.ModelChoiceFilter(
        queryset=Department.objects.filter(is_active=True),
        label='Phòng ban'
    )
    position = django_filters.ModelChoiceFilter(
        queryset=Position.objects.filter(is_active=True),
        label='Chức vụ'
    )
    is_active = django_filters.BooleanFilter(label='Đang làm việc')

    class Meta:
        model = Employee
        fields = ['department', 'position', 'is_active']

    def filter_search(self, queryset, name, value):
        return queryset.filter(
            models.Q(employee_code__icontains=value) |
            models.Q(full_name__icontains=value) |
            models.Q(phone__icontains=value) |
            models.Q(personal_email__icontains=value)
        )


class LeaveRequestFilter(django_filters.FilterSet):
    search = django_filters.CharFilter(method='filter_search', label='Tìm kiếm')
    leave_type = django_filters.ModelChoiceFilter(
        queryset=LeaveType.objects.filter(is_active=True),
        label='Loại nghỉ phép'
    )
    status = django_filters.ChoiceFilter(
        choices=LeaveRequest.STATUS_CHOICES,
        label='Trạng thái'
    )
    start_date = django_filters.DateFilter(
        field_name='start_date',
        lookup_expr='gte',
        label='Từ ngày'
    )
    end_date = django_filters.DateFilter(
        field_name='end_date',
        lookup_expr='lte',
        label='Đến ngày'
    )

    class Meta:
        model = LeaveRequest
        fields = ['leave_type', 'status', 'start_date', 'end_date']

    def filter_search(self, queryset, name, value):
        return queryset.filter(
            models.Q(employee__full_name__icontains=value) |
            models.Q(reason__icontains=value)
        )
