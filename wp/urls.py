from django.urls import path
from . import views

app_name = 'wp'

urlpatterns = [
    # Dashboard
    path('', views.WorkProgramDashboardView.as_view(), name='dashboard'),
    
    # Work Categories
    path('categories/', views.WorkCategoryListView.as_view(), name='category_list'),
    path('categories/tree/', views.WorkCategoryTreeView.as_view(), name='category_tree'),
    path('categories/create/', views.WorkCategoryCreateView.as_view(), name='category_create'),
    path('categories/<int:pk>/', views.WorkCategoryDetailView.as_view(), name='category_detail'),
    path('categories/<int:pk>/edit/', views.WorkCategoryUpdateView.as_view(), name='category_edit'),
    path('categories/<int:pk>/delete/', views.WorkCategoryDeleteView.as_view(), name='category_delete'),
    
    # Work Programs
    path('programs/', views.WorkProgramListView.as_view(), name='program_list'),
    path('programs/create/', views.WorkProgramCreateView.as_view(), name='program_create'),
    path('programs/<int:pk>/', views.WorkProgramDetailView.as_view(), name='program_detail'),
    path('programs/<int:pk>/edit/', views.WorkProgramUpdateView.as_view(), name='program_edit'),
    path('programs/<int:pk>/delete/', views.WorkProgramDeleteView.as_view(), name='program_delete'),
    path('programs/<int:pk>/approve/', views.approve_program, name='program_approve'),
    path('programs/<int:pk>/reject/', views.reject_program, name='program_reject'),
    
    # Work Tasks
    path('programs/<int:program_pk>/tasks/create/', views.WorkTaskCreateView.as_view(), name='task_create'),
    path('tasks/<int:pk>/', views.WorkTaskDetailView.as_view(), name='task_detail'),
    path('tasks/<int:pk>/edit/', views.WorkTaskUpdateView.as_view(), name='task_edit'),
    path('tasks/<int:pk>/delete/', views.WorkTaskDeleteView.as_view(), name='task_delete'),
    
    # Task Results
    path('tasks/<int:task_pk>/results/create/', views.TaskResultCreateView.as_view(), name='result_create'),
    path('results/<int:pk>/edit/', views.TaskResultUpdateView.as_view(), name='result_edit'),
    path('results/<int:pk>/delete/', views.TaskResultDeleteView.as_view(), name='result_delete'),
    
    # Extra Program Tasks
    path('extra-tasks/', views.ExtraProgramTaskListView.as_view(), name='extra_task_list'),
    path('extra-tasks/create/', views.ExtraProgramTaskCreateView.as_view(), name='extra_task_create'),
    path('extra-tasks/<int:pk>/', views.ExtraProgramTaskDetailView.as_view(), name='extra_task_detail'),
    path('extra-tasks/<int:pk>/edit/', views.ExtraProgramTaskUpdateView.as_view(), name='extra_task_edit'),
    path('extra-tasks/<int:pk>/delete/', views.ExtraProgramTaskDeleteView.as_view(), name='extra_task_delete'),
    
    # Extra Task Results
    path('extra-tasks/<int:task_pk>/results/create/', views.ExtraTaskResultCreateView.as_view(), name='extra_result_create'),
    path('extra-results/<int:pk>/edit/', views.ExtraTaskResultUpdateView.as_view(), name='extra_result_edit'),
    path('extra-results/<int:pk>/delete/', views.ExtraTaskResultDeleteView.as_view(), name='extra_result_delete'),
    
        # Reports
    path('reports/', views.ReportListView.as_view(), name='report_list'),
    path('reports/department/', views.DepartmentReportView.as_view(), name='report_department'),
    path('reports/period/', views.PeriodReportView.as_view(), name='report_period'),
    path('reports/summary/', views.SummaryReportView.as_view(), name='report_summary'),
    path('reports/program/', views.ProgramReportView.as_view(), name='report_program'),
    path('reports/result/', views.ResultReportView.as_view(), name='report_result'),
    path('reports/statistics/', views.StatisticsReportView.as_view(), name='report_statistics'),

    # API endpoints for AJAX
    path('api/categories/', views.api_get_categories, name='api_categories'),
    path('api/tasks/reorder/', views.api_task_reorder, name='api_task_reorder'),
]
