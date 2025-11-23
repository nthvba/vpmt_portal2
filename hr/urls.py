from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

app_name = 'hr'

# API Router
router = DefaultRouter()
router.register(r'departments', views.DepartmentViewSet, basename='api-department')
router.register(r'positions', views.PositionViewSet, basename='api-position')
router.register(r'employees', views.EmployeeViewSet, basename='api-employee')
router.register(r'leave-types', views.LeaveTypeViewSet, basename='api-leavetype')
router.register(r'leave-requests', views.LeaveRequestViewSet, basename='api-leaverequest')

urlpatterns = [
    # Dashboard
    path('', views.hr_dashboard, name='dashboard'),
    
    # Departments
    path('departments/', views.department_list, name='department_list'),
    path('departments/create/', views.department_create, name='department_create'),
    path('departments/<int:pk>/', views.department_detail, name='department_detail'),
    path('departments/<int:pk>/edit/', views.department_edit, name='department_edit'),
    path('departments/<int:pk>/delete/', views.department_delete, name='department_delete'),
    
    # Positions
    path('positions/', views.position_list, name='position_list'),
    path('positions/create/', views.position_create, name='position_create'),
    path('positions/<int:pk>/', views.position_detail, name='position_detail'),
    path('positions/<int:pk>/edit/', views.position_edit, name='position_edit'),
    path('positions/<int:pk>/delete/', views.position_delete, name='position_delete'),
    
    # Employees
    path('employees/', views.employee_list, name='employee_list'),
    path('employees/create/', views.employee_create, name='employee_create'),
    path('employees/<int:pk>/', views.employee_detail, name='employee_detail'),
    path('employees/<int:pk>/edit/', views.employee_edit, name='employee_edit'),
    path('employees/<int:pk>/delete/', views.employee_delete, name='employee_delete'),
        
    # Employee Document URLs
    path('employees/<int:employee_pk>/documents/', views.employee_documents, name='employee_documents'),
    path('employees/<int:employee_pk>/documents/<int:document_pk>/update/', views.document_update, name='document_update'),
    path('employees/<int:employee_pk>/documents/upload/', views.document_upload, name='document_upload'),
    path('documents/<int:pk>/update/', views.document_update, name='document_update'),
    path('documents/<int:pk>/delete/', views.document_delete, name='document_delete'),
    path('documents/<int:pk>/download/', views.document_download, name='document_download'),
    
    # Leave Requests
    path('leave-requests/', views.leave_request_list, name='leave_request_list'),
    path('leave-requests/create/', views.leave_request_create, name='leave_request_create'),
    path('leave-requests/<int:pk>/', views.leave_request_detail, name='leave_request_detail'),
    path('leave-requests/<int:pk>/edit/', views.leave_request_edit, name='leave_request_edit'),
    path('leave-requests/<int:pk>/delete/', views.leave_request_delete, name='leave_request_delete'),
    path('leave-requests/<int:pk>/approve/', views.leave_request_approve, name='leave_request_approve'),
    path('leave-requests/<int:pk>/reject/', views.leave_request_reject, name='leave_request_reject'),
    path('leave-requests/<int:pk>/cancel/', views.leave_request_cancel, name='leave_request_cancel'),
    
    # Reports
    path('reports/', views.reports_index, name='reports'),
    path('reports/employees/', views.employee_report, name='employee_report'),
    path('reports/leave/', views.leave_report, name='leave_report'),
    path('reports/birthdays/', views.birthday_report, name='birthday_report'),
    path('reports/export/employees/', views.export_employees, name='export_employees'),
    path('reports/export/leaves/', views.export_leaves, name='export_leaves'),
    
    # API
    path('api/', include(router.urls)),
    #path('api/employees/search/', views.employee_search_api, name='employee_search_api'),
]
