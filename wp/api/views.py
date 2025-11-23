from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Q, Count, Prefetch
from django.utils import timezone

from ..models import (
    WorkCategory, WorkProgram, WorkTask, TaskResult,
    ExtraProgramTask, ExtraTaskResult
)
from .serializers import (
    WorkCategorySerializer, WorkCategoryTreeSerializer,
    WorkProgramListSerializer, WorkProgramDetailSerializer,
    WorkProgramCreateSerializer, WorkTaskSerializer,
    TaskResultSerializer, ExtraProgramTaskSerializer,
    DashboardStatsSerializer
)
from .permissions import IsOwnerOrReadOnly, CanApproveProgram


class WorkCategoryViewSet(viewsets.ModelViewSet):
    """
    API endpoint for work categories
    """
    queryset = WorkCategory.objects.filter(is_active=True)
    serializer_class = WorkCategorySerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['code', 'name']
    ordering_fields = ['level', 'order', 'created_at']
    ordering = ['level', 'order']
    
    @action(detail=False, methods=['get'])
    def tree(self, request):
        """Get category tree structure"""
        root_categories = WorkCategory.objects.filter(
            parent__isnull=True,
            is_active=True
        ).order_by('order')
        serializer = WorkCategoryTreeSerializer(root_categories, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def children(self, request, pk=None):
        """Get children of a category"""
        category = self.get_object()
        children = category.children.filter(is_active=True)
        serializer = self.get_serializer(children, many=True)
        return Response(serializer.data)


class WorkProgramViewSet(viewsets.ModelViewSet):
    """
    API endpoint for work programs
    """
    queryset = WorkProgram.objects.select_related('department', 'created_by')
    permission_classes = [IsAuthenticated, IsOwnerOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['department', 'status', 'period_type', 'year', 'month', 'quarter']
    search_fields = ['code', 'name', 'description']
    ordering_fields = ['created_at', 'year', 'code']
    ordering = ['-year', '-created_at']
    
    def get_serializer_class(self):
        if self.action == 'list':
            return WorkProgramListSerializer
        elif self.action in ['create', 'update', 'partial_update']:
            return WorkProgramCreateSerializer
        return WorkProgramDetailSerializer
    
    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)
    
    @action(detail=True, methods=['post'], permission_classes=[CanApproveProgram])
    def approve(self, request, pk=None):
        """Approve a work program"""
        program = self.get_object()
        
        if program.status != 'pending':
            return Response(
                {'error': 'Chỉ có thể phê duyệt chương trình đang chờ phê duyệt'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        program.status = 'approved'
        program.approved_by = request.user
        program.approved_at = timezone.now()
        program.approval_note = request.data.get('note', '')
        program.save()
        
        serializer = self.get_serializer(program)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'], permission_classes=[CanApproveProgram])
    def reject(self, request, pk=None):
        """Reject a work program"""
        program = self.get_object()
        
        if program.status != 'pending':
            return Response(
                {'error': 'Chỉ có thể từ chối chương trình đang chờ phê duyệt'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        note = request.data.get('note')
        if not note:
            return Response(
                {'error': 'Vui lòng nhập lý do từ chối'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        program.status = 'rejected'
        program.approved_by = request.user
        program.approved_at = timezone.now()
        program.approval_note = note
        program.save()
        
        serializer = self.get_serializer(program)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def statistics(self, request, pk=None):
        """Get program statistics"""
        program = self.get_object()
        
        stats = {
            'total_tasks': program.get_total_tasks(),
            'completed_tasks': program.get_completed_tasks(),
            'completion_rate': program.get_completion_rate(),
            'tasks_by_category': []
        }
        
        # Tasks by category
        tasks = program.tasks.values('work_category__name').annotate(
            count=Count('id')
        )
        stats['tasks_by_category'] = list(tasks)
        
        return Response(stats)


class WorkTaskViewSet(viewsets.ModelViewSet):
    """
    API endpoint for work tasks
    """
    queryset = WorkTask.objects.select_related(
        'work_program', 'work_category', 'director', 'assignee'
    )
    serializer_class = WorkTaskSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['work_program', 'work_category', 'assignee', 'director']
    search_fields = ['content']
    ordering_fields = ['deadline', 'order', 'created_at']
    ordering = ['order', 'deadline']
    
    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)
    
    @action(detail=False, methods=['get'])
    def my_tasks(self, request):
        """Get tasks assigned to current user"""
        tasks = self.get_queryset().filter(assignee=request.user)
        serializer = self.get_serializer(tasks, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def overdue(self, request):
        """Get overdue tasks"""
        today = timezone.now().date()
        tasks = self.get_queryset().filter(deadline__lt=today)
        serializer = self.get_serializer(tasks, many=True)
        return Response(serializer.data)


class TaskResultViewSet(viewsets.ModelViewSet):
    """
    API endpoint for task results
    """
    queryset = TaskResult.objects.select_related('work_task', 'executor')
    serializer_class = TaskResultSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['work_task', 'executor', 'completion_status']
    ordering_fields = ['completion_date', 'created_at']
    ordering = ['-created_at']
    
    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class ExtraProgramTaskViewSet(viewsets.ModelViewSet):
    """
    API endpoint for extra program tasks
    """
    queryset = ExtraProgramTask.objects.select_related(
        'department', 'work_category', 'director', 'assignee'
    )
    serializer_class = ExtraProgramTaskSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['department', 'work_category', 'assignee', 'year', 'month', 'quarter']
    search_fields = ['content']
    ordering_fields = ['deadline', 'order', 'created_at']
    ordering = ['-year', 'order']
    
    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class DashboardViewSet(viewsets.ViewSet):
    """
    API endpoint for dashboard statistics
    """
    permission_classes = [IsAuthenticated]
    
    @action(detail=False, methods=['get'])
    def stats(self, request):
        """Get dashboard statistics"""
        year = request.query_params.get('year', timezone.now().year)
        department_id = request.query_params.get('department')
        
        # Base queryset
        programs = WorkProgram.objects.filter(year=year)
        if department_id:
            programs = programs.filter(department_id=department_id)
        
        # Calculate statistics
        total_programs = programs.count()
        
        # Programs by status
        programs_by_status = {}
        for status_choice in WorkProgram.STATUS_CHOICES:
            count = programs.filter(status=status_choice[0]).count()
            programs_by_status[status_choice[1]] = count
        
        # Tasks statistics
        tasks = WorkTask.objects.filter(work_program__in=programs)
        total_tasks = tasks.count()
        
        completed_tasks = 0
        for task in tasks:
            if task.results.filter(completion_status='completed').exists():
                completed_tasks += 1
        
        overdue_tasks = tasks.filter(deadline__lt=timezone.now().date()).count()
        
        completion_rate = round(
            (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0,
            2
        )
        
        # Tasks by category
        tasks_by_category = list(
            tasks.values('work_category__name').annotate(
                count=Count('id')
            ).order_by('-count')[:5]
        )
        
        # Recent programs
        recent_programs = programs.order_by('-created_at')[:5]
        
        data = {
            'total_programs': total_programs,
            'total_tasks': total_tasks,
            'completed_tasks': completed_tasks,
            'overdue_tasks': overdue_tasks,
            'completion_rate': completion_rate,
            'programs_by_status': programs_by_status,
            'tasks_by_category': tasks_by_category,
            'recent_programs': WorkProgramListSerializer(recent_programs, many=True).data
        }
        
        serializer = DashboardStatsSerializer(data)
        return Response(serializer.data)
