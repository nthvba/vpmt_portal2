from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    WorkCategoryViewSet, WorkProgramViewSet, WorkTaskViewSet,
    TaskResultViewSet, ExtraProgramTaskViewSet, DashboardViewSet
)

router = DefaultRouter()
router.register(r'categories', WorkCategoryViewSet, basename='category')
router.register(r'programs', WorkProgramViewSet, basename='program')
router.register(r'tasks', WorkTaskViewSet, basename='task')
router.register(r'results', TaskResultViewSet, basename='result')
router.register(r'extra-tasks', ExtraProgramTaskViewSet, basename='extra-task')
router.register(r'dashboard', DashboardViewSet, basename='dashboard')

urlpatterns = [
    path('', include(router.urls)),
]
