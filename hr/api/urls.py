from django.urls import path
from . import views

app_name = 'hr_api'

urlpatterns = [
    # Employee API
    path('employees/', views.EmployeeListAPI.as_view(), name='employee_list'),
    path('employees/<int:pk>/', views.EmployeeDetailAPI.as_view(), name='employee_detail'),
    path('employees/<int:pk>/leave-info/', views.EmployeeLeaveInfoAPI.as_view(), name='employee_leave_info'),
    path('employees/birthdays-this-month/', views.BirthdaysThisMonthAPI.as_view(), name='birthdays_this_month'),
    
    # Leave Type API
    path('leave-types/', views.LeaveTypeListAPI.as_view(), name='leave_type_list'),
    path('leave-types/<int:pk>/', views.LeaveTypeDetailAPI.as_view(), name='leave_type_detail'),
    
    # Leave Request API
    path('leave-requests/', views.LeaveRequestListAPI.as_view(), name='leave_request_list'),
    path('leave-requests/<int:pk>/', views.LeaveRequestDetailAPI.as_view(), name='leave_request_detail'),
    
    # Department API
    path('departments/', views.DepartmentListAPI.as_view(), name='department_list'),
    path('departments/<int:pk>/', views.DepartmentDetailAPI.as_view(), name='department_detail'),
    
    # Position API
    path('positions/', views.PositionListAPI.as_view(), name='position_list'),
    
    # Utility API
    path('generate-employee-code/', views.GenerateEmployeeCodeAPI.as_view(), name='generate_employee_code'),
    path('bulk-delete/', views.BulkDeleteAPI.as_view(), name='bulk_delete'),
]
