from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView, TemplateView, View
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.contrib.auth.decorators import login_required, permission_required
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.urls import reverse_lazy, reverse
from django.db.models import Q, Count, Prefetch
from django.http import JsonResponse, HttpResponse
from django.utils import timezone
from datetime import datetime
from django.conf import settings
from django.core.mail import send_mail
import json

from .models import (
    WorkCategory, WorkProgram, WorkTask, TaskResult,
    ExtraProgramTask, ExtraTaskResult
)
from .forms import (
    WorkCategoryForm, WorkProgramForm, WorkTaskForm, TaskResultForm,
    ExtraProgramTaskForm, ExtraTaskResultForm, WorkProgramFilterForm
)
from apps.hr.models import Department, Employee


class WorkProgramDashboardView(LoginRequiredMixin, TemplateView):
    """Dashboard chương trình công tác"""
    template_name = 'wp/dashboard.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        
        # Lấy phòng ban của user
        try:
            employee = Employee.objects.get(user=user)
            user_department = employee.department
        except Employee.DoesNotExist:
            user_department = None
        
        # Thống kê chung
        if user_department:
            programs = WorkProgram.objects.filter(department=user_department)
            tasks = WorkTask.objects.filter(work_program__department=user_department)
        else:
            programs = WorkProgram.objects.all()
            tasks = WorkTask.objects.all()
        
        context['total_programs'] = programs.count()
        context['pending_programs'] = programs.filter(status='pending').count()
        context['approved_programs'] = programs.filter(status='approved').count()
        context['total_tasks'] = tasks.count()
        
        # Công việc sắp đến hạn (trong 7 ngày tới)
        from datetime import timedelta
        upcoming_deadline = timezone.now().date() + timedelta(days=7)
        context['upcoming_tasks'] = tasks.filter(
            deadline__lte=upcoming_deadline,
            deadline__gte=timezone.now().date()
        ).order_by('deadline')[:5]
        
        # Công việc quá hạn
        context['overdue_tasks'] = tasks.filter(
            deadline__lt=timezone.now().date()
        ).exclude(
            results__completion_status__in=['completed_on_time', 'completed_late']
        ).order_by('deadline')[:5]
        
        # Chương trình công tác gần đây
        context['recent_programs'] = programs.order_by('-created_at')[:5]
        
        # Thống kê theo trạng thái
        context['status_stats'] = {
            'draft': programs.filter(status='draft').count(),
            'pending': programs.filter(status='pending').count(),
            'approved': programs.filter(status='approved').count(),
            'rejected': programs.filter(status='rejected').count(),
        }
        
        return context


# ==================== Work Category Views ====================

class WorkCategoryListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """Danh sách danh mục công việc"""
    model = WorkCategory
    template_name = 'wp/categories/list.html'
    context_object_name = 'categories'
    permission_required = 'wp.view_workcategory'
    paginate_by = 20
    
    def get_queryset(self):
        queryset = WorkCategory.objects.select_related('parent', 'created_by').all()
        
        search = self.request.GET.get('search')
        if search:
            queryset = queryset.filter(
                Q(code__icontains=search) | Q(name__icontains=search)
            )
        
        level = self.request.GET.get('level')
        if level:
            queryset = queryset.filter(level=level)
        
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['search'] = self.request.GET.get('search', '')
        context['level'] = self.request.GET.get('level', '')
        return context


class WorkCategoryTreeView(LoginRequiredMixin, PermissionRequiredMixin, TemplateView):
    """Hiển thị danh mục công việc dạng cây"""
    template_name = 'wp/categories/tree.html'
    permission_required = 'wp.view_workcategory'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Lấy tất cả danh mục cấp 1
        level1_categories = WorkCategory.objects.filter(
            level=1, is_active=True
        ).prefetch_related(
            Prefetch('children', queryset=WorkCategory.objects.filter(is_active=True).prefetch_related('children'))
        ).order_by('order', 'code')
        
        context['categories'] = level1_categories
        return context


class WorkCategoryDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    """Chi tiết danh mục công việc"""
    model = WorkCategory
    template_name = 'wp/categories/detail.html'
    context_object_name = 'category'
    permission_required = 'wp.view_workcategory'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        category = self.object
        
        # Add username to context
        context['username'] = self.request.user.username
        
        # Lấy danh sách công việc sử dụng danh mục này
        context['tasks'] = WorkTask.objects.filter(
            work_category=category
        ).select_related('work_program', 'assignee')[:10]
        
        # Lấy danh mục con
        context['children'] = category.children.filter(is_active=True)
        
        return context


class WorkCategoryCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    """Tạo danh mục công việc"""
    model = WorkCategory
    form_class = WorkCategoryForm
    template_name = 'wp/categories/form.html'
    permission_required = 'wp.add_workcategory'
    success_url = reverse_lazy('wp:category_list')
    
    def form_valid(self, form):
        form.instance.created_by = self.request.user
        messages.success(self.request, 'Tạo danh mục công việc thành công!')
        return super().form_valid(form)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Thêm danh mục công việc'
        return context


class WorkCategoryUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    """Cập nhật danh mục công việc"""
    model = WorkCategory
    form_class = WorkCategoryForm
    template_name = 'wp/categories/form.html'
    permission_required = 'wp.change_workcategory'
    success_url = reverse_lazy('wp:category_list')
    
    def form_valid(self, form):
        messages.success(self.request, 'Cập nhật danh mục công việc thành công!')
        return super().form_valid(form)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Sửa danh mục công việc'
        return context


class WorkCategoryDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    """Xóa danh mục công việc"""
    model = WorkCategory
    template_name = 'wp/categories/delete.html'
    permission_required = 'wp.delete_workcategory'
    success_url = reverse_lazy('wp:category_list')
    
    def delete(self, request, *args, **kwargs):
        messages.success(request, 'Xóa danh mục công việc thành công!')
        return super().delete(request, *args, **kwargs)


# ==================== Work Program Views ====================

class WorkProgramListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """Danh sách chương trình công tác"""
    model = WorkProgram
    template_name = 'wp/programs/list.html'
    context_object_name = 'programs'
    permission_required = 'wp.view_workprogram'
    paginate_by = 20
    
    def get_queryset(self):
        queryset = WorkProgram.objects.select_related(
            'department', 'created_by', 'approved_by'
        ).prefetch_related('tasks').all()
        
        # Lọc theo phòng ban của user
        try:
            employee = Employee.objects.get(user=self.request.user)
            if not self.request.user.is_superuser:
                queryset = queryset.filter(department=employee.department)
        except Employee.DoesNotExist:
            pass
        
        # Tìm kiếm
        search = self.request.GET.get('search')
        if search:
            queryset = queryset.filter(
                Q(code__icontains=search) | Q(name__icontains=search)
            )
        
        # Lọc theo phòng ban
        department = self.request.GET.get('department')
        if department:
            queryset = queryset.filter(department_id=department)
        
        # Lọc theo loại kỳ
        period_type = self.request.GET.get('period_type')
        if period_type:
            queryset = queryset.filter(period_type=period_type)
        
        # Lọc theo năm
        year = self.request.GET.get('year')
        if year:
            queryset = queryset.filter(year=year)
        
        # Lọc theo trạng thái
        status = self.request.GET.get('status')
        if status:
            queryset = queryset.filter(status=status)
        
        return queryset.order_by('-year', '-created_at')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['filter_form'] = WorkProgramFilterForm(self.request.GET)
        context['search'] = self.request.GET.get('search', '')
        return context


class WorkProgramDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    """Chi tiết chương trình công tác"""
    model = WorkProgram
    template_name = 'wp/programs/detail.html'
    context_object_name = 'program'
    permission_required = 'wp.view_workprogram'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        program = self.object
        
        # Lấy danh sách công việc
        tasks = program.tasks.select_related(
            'work_category', 'director', 'assignee'
        ).prefetch_related('results').order_by('order', 'deadline')
        
        context['tasks'] = tasks
        context['total_tasks'] = tasks.count()
        
        # Thống kê kết quả
        completed_tasks = tasks.filter(
            results__completion_status__in=['completed_on_time', 'completed_late']
        ).distinct()
        context['completed_tasks'] = completed_tasks.count()
        
        if context['total_tasks'] > 0:
            context['completion_rate'] = round(
                (context['completed_tasks'] / context['total_tasks']) * 100, 2
            )
        else:
            context['completion_rate'] = 0
        
        # Kiểm tra quyền phê duyệt
        try:
            employee = Employee.objects.get(user=self.request.user)
            context['can_approve'] = (
                program.department.manager == employee or
                self.request.user.is_superuser
            )
        except Employee.DoesNotExist:
            context['can_approve'] = self.request.user.is_superuser
        
        return context


class WorkProgramCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    """Tạo chương trình công tác"""
    model = WorkProgram
    form_class = WorkProgramForm
    template_name = 'wp/programs/form.html'
    permission_required = 'wp.add_workprogram'
    
    def form_valid(self, form):
        form.instance.created_by = self.request.user
        form.instance.status = 'draft'
        messages.success(self.request, 'Tạo chương trình công tác thành công!')
        return super().form_valid(form)
    
    def get_success_url(self):
        return reverse('wp:program_detail', kwargs={'pk': self.object.pk})
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Thêm chương trình công tác'
        return context


class WorkProgramUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    """Cập nhật chương trình công tác"""
    model = WorkProgram
    form_class = WorkProgramForm
    template_name = 'wp/programs/form.html'
    permission_required = 'wp.change_workprogram'
    
    def get_queryset(self):
        queryset = super().get_queryset()
        # Chỉ cho phép sửa nếu là người tạo hoặc là admin
        if not self.request.user.is_superuser:
            queryset = queryset.filter(created_by=self.request.user)
        return queryset
    
    def form_valid(self, form):
        messages.success(self.request, 'Cập nhật chương trình công tác thành công!')
        return super().form_valid(form)
    
    def get_success_url(self):
        return reverse('wp:program_detail', kwargs={'pk': self.object.pk})
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Sửa chương trình công tác'
        return context


class WorkProgramDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    """Xóa chương trình công tác"""
    model = WorkProgram
    template_name = 'wp/programs/delete.html'
    permission_required = 'wp.delete_workprogram'
    success_url = reverse_lazy('wp:program_list')
    
    def get_queryset(self):
        queryset = super().get_queryset()
        # Chỉ cho phép xóa nếu là người tạo hoặc là admin
        if not self.request.user.is_superuser:
            queryset = queryset.filter(created_by=self.request.user)
        return queryset
    
    def delete(self, request, *args, **kwargs):
        messages.success(request, 'Xóa chương trình công tác thành công!')
        return super().delete(request, *args, **kwargs)


class WorkProgramApproveView(LoginRequiredMixin, PermissionRequiredMixin, View):
    """Phê duyệt chương trình công tác"""
    permission_required = 'wp.change_workprogram'
    
    def post(self, request, pk):
        program = get_object_or_404(WorkProgram, pk=pk)
        
        # Kiểm tra quyền phê duyệt
        try:
            employee = Employee.objects.get(user=request.user)
            can_approve = (
                program.department.manager == employee or
                request.user.is_superuser
            )
        except Employee.DoesNotExist:
            can_approve = request.user.is_superuser
        
        if not can_approve:
            messages.error(request, 'Bạn không có quyền phê duyệt chương trình này!')
            return redirect('wp:program_detail', pk=pk)
        
        program.status = 'approved'
        program.approved_by = request.user
        program.approved_at = timezone.now()
        program.approval_note = request.POST.get('note', '')
        program.save()
        
        messages.success(request, 'Phê duyệt chương trình công tác thành công!')
        return redirect('wp:program_detail', pk=pk)


class WorkProgramRejectView(LoginRequiredMixin, PermissionRequiredMixin, View):
    """Từ chối chương trình công tác"""
    permission_required = 'wp.change_workprogram'
    
    def post(self, request, pk):
        program = get_object_or_404(WorkProgram, pk=pk)
        
        # Kiểm tra quyền phê duyệt
        try:
            employee = Employee.objects.get(user=request.user)
            can_approve = (
                program.department.manager == employee or
                request.user.is_superuser
            )
        except Employee.DoesNotExist:
            can_approve = request.user.is_superuser
        
        if not can_approve:
            messages.error(request, 'Bạn không có quyền từ chối chương trình này!')
            return redirect('wp:program_detail', pk=pk)
        
        program.status = 'rejected'
        program.approved_by = request.user
        program.approved_at = timezone.now()
        program.approval_note = request.POST.get('note', '')
        program.save()
        
        messages.success(request, 'Từ chối chương trình công tác thành công!')
        return redirect('wp:program_detail', pk=pk)


# ==================== Work Task Views ====================

class WorkTaskDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    """Chi tiết công việc"""
    model = WorkTask
    template_name = 'wp/tasks/detail.html'
    context_object_name = 'task'
    permission_required = 'wp.view_worktask'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        task = self.object
        
        # Lấy danh sách kết quả thực hiện
        context['results'] = task.results.select_related(
            'executor', 'created_by'
        ).prefetch_related('coordinators').order_by('-created_at')
        
        return context


class WorkTaskCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    """Tạo công việc"""
    model = WorkTask
    form_class = WorkTaskForm
    template_name = 'wp/tasks/form.html'
    permission_required = 'wp.add_worktask'
    
    def dispatch(self, request, *args, **kwargs):
        self.program = get_object_or_404(WorkProgram, pk=kwargs['program_pk'])
        return super().dispatch(request, *args, **kwargs)
    
    def form_valid(self, form):
        form.instance.work_program = self.program
        form.instance.created_by = self.request.user
        messages.success(self.request, 'Thêm công việc thành công!')
        return super().form_valid(form)
    
    def get_success_url(self):
        return reverse('wp:program_detail', kwargs={'pk': self.program.pk})
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Thêm công việc'
        context['program'] = self.program
        return context


class WorkTaskUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    """Cập nhật công việc"""
    model = WorkTask
    form_class = WorkTaskForm
    template_name = 'wp/tasks/form.html'
    permission_required = 'wp.change_worktask'
    
    def form_valid(self, form):
        messages.success(self.request, 'Cập nhật công việc thành công!')
        return super().form_valid(form)
    
    def get_success_url(self):
        return reverse('wp:program_detail', kwargs={'pk': self.object.work_program.pk})
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Sửa công việc'
        context['program'] = self.object.work_program
        return context


class WorkTaskDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    """Xóa công việc"""
    model = WorkTask
    template_name = 'wp/tasks/delete.html'
    permission_required = 'wp.delete_worktask'
    
    def get_success_url(self):
        return reverse('wp:program_detail', kwargs={'pk': self.object.work_program.pk})
    
    def delete(self, request, *args, **kwargs):
        messages.success(request, 'Xóa công việc thành công!')
        return super().delete(request, *args, **kwargs)


# ==================== Task Result Views ====================

class TaskResultCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    """Tạo kết quả thực hiện"""
    model = TaskResult
    form_class = TaskResultForm
    template_name = 'wp/results/form.html'
    permission_required = 'wp.add_taskresult'
    
    def dispatch(self, request, *args, **kwargs):
        self.task = get_object_or_404(WorkTask, pk=kwargs['task_pk'])
        return super().dispatch(request, *args, **kwargs)
    
    def form_valid(self, form):
        form.instance.work_task = self.task
        form.instance.created_by = self.request.user
        messages.success(self.request, 'Thêm kết quả thực hiện thành công!')
        return super().form_valid(form)
    
    def get_success_url(self):
        return reverse('wp:task_detail', kwargs={'pk': self.task.pk})
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Thêm kết quả thực hiện'
        context['task'] = self.task
        return context


class TaskResultUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    """Cập nhật kết quả thực hiện"""
    model = TaskResult
    form_class = TaskResultForm
    template_name = 'wp/results/form.html'
    permission_required = 'wp.change_taskresult'
    
    def form_valid(self, form):
        messages.success(self.request, 'Cập nhật kết quả thực hiện thành công!')
        return super().form_valid(form)
    
    def get_success_url(self):
        return reverse('wp:task_detail', kwargs={'pk': self.object.work_task.pk})
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Sửa kết quả thực hiện'
        context['task'] = self.object.work_task
        return context


class TaskResultDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    """Xóa kết quả thực hiện"""
    model = TaskResult
    template_name = 'wp/results/delete.html'
    permission_required = 'wp.delete_taskresult'
    
    def get_success_url(self):
        return reverse('wp:task_detail', kwargs={'pk': self.object.work_task.pk})
    
    def delete(self, request, *args, **kwargs):
        messages.success(request, 'Xóa kết quả thực hiện thành công!')
        return super().delete(request, *args, **kwargs)


# ==================== Extra Program Task Views ====================

class ExtraProgramTaskListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """Danh sách công việc ngoài chương trình"""
    model = ExtraProgramTask
    template_name = 'wp/extra_tasks/list.html'
    context_object_name = 'tasks'
    permission_required = 'wp.view_extraprogramtask'
    paginate_by = 20
    
    def get_queryset(self):
        queryset = ExtraProgramTask.objects.select_related(
            'department', 'work_category', 'director', 'assignee', 'created_by'
        ).all()
        
        # Lọc theo phòng ban của user
        try:
            employee = Employee.objects.get(user=self.request.user)
            if not self.request.user.is_superuser:
                queryset = queryset.filter(department=employee.department)
        except Employee.DoesNotExist:
            pass
        
        # Tìm kiếm
        search = self.request.GET.get('search')
        if search:
            queryset = queryset.filter(content__icontains=search)
        
        # Lọc theo phòng ban
        department = self.request.GET.get('department')
        if department:
            queryset = queryset.filter(department_id=department)
        
        # Lọc theo năm
        year = self.request.GET.get('year')
        if year:
            queryset = queryset.filter(year=year)
        
        return queryset.order_by('-year', '-created_at')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['search'] = self.request.GET.get('search', '')
        context['departments'] = Department.objects.filter(is_active=True)
        return context


class ExtraProgramTaskDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    """Chi tiết công việc ngoài chương trình"""
    model = ExtraProgramTask
    template_name = 'wp/extra_tasks/detail.html'
    context_object_name = 'task'
    permission_required = 'wp.view_extraprogramtask'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        task = self.object
        
        # Lấy danh sách kết quả thực hiện
        context['results'] = task.results.select_related(
            'executor', 'created_by'
        ).prefetch_related('coordinators').order_by('-created_at')
        
        return context


class ExtraProgramTaskCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    """Tạo công việc ngoài chương trình"""
    model = ExtraProgramTask
    form_class = ExtraProgramTaskForm
    template_name = 'wp/extra_tasks/form.html'
    permission_required = 'wp.add_extraprogramtask'
    success_url = reverse_lazy('wp:extra_task_list')
    
    def form_valid(self, form):
        form.instance.created_by = self.request.user
        messages.success(self.request, 'Thêm công việc ngoài chương trình thành công!')
        return super().form_valid(form)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Thêm công việc ngoài chương trình'
        return context


class ExtraProgramTaskUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    """Cập nhật công việc ngoài chương trình"""
    model = ExtraProgramTask
    form_class = ExtraProgramTaskForm
    template_name = 'wp/extra_tasks/form.html'
    permission_required = 'wp.change_extraprogramtask'
    
    def form_valid(self, form):
        messages.success(self.request, 'Cập nhật công việc ngoài chương trình thành công!')
        return super().form_valid(form)
    
    def get_success_url(self):
        return reverse('wp:extra_task_detail', kwargs={'pk': self.object.pk})
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Sửa công việc ngoài chương trình'
        return context


class ExtraProgramTaskDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    """Xóa công việc ngoài chương trình"""
    model = ExtraProgramTask
    template_name = 'wp/extra_tasks/delete.html'
    permission_required = 'wp.delete_extraprogramtask'
    success_url = reverse_lazy('wp:extra_task_list')
    
    def delete(self, request, *args, **kwargs):
        messages.success(request, 'Xóa công việc ngoài chương trình thành công!')
        return super().delete(request, *args, **kwargs)


# ==================== Extra Task Result Views ====================

class ExtraTaskResultCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    """Tạo kết quả ngoài chương trình"""
    model = ExtraTaskResult
    form_class = ExtraTaskResultForm
    template_name = 'wp/extra_results/form.html'
    permission_required = 'wp.add_extrataskresult'
    
    def dispatch(self, request, *args, **kwargs):
        self.task = get_object_or_404(ExtraProgramTask, pk=kwargs['task_pk'])
        return super().dispatch(request, *args, **kwargs)
    
    def form_valid(self, form):
        form.instance.extra_task = self.task
        form.instance.created_by = self.request.user
        messages.success(self.request, 'Thêm kết quả thực hiện thành công!')
        return super().form_valid(form)
    
    def get_success_url(self):
        return reverse('wp:extra_task_detail', kwargs={'pk': self.task.pk})
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Thêm kết quả thực hiện'
        context['task'] = self.task
        return context


class ExtraTaskResultUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    """Cập nhật kết quả ngoài chương trình"""
    model = ExtraTaskResult
    form_class = ExtraTaskResultForm
    template_name = 'wp/extra_results/form.html'
    permission_required = 'wp.change_extrataskresult'
    
    def form_valid(self, form):
        messages.success(self.request, 'Cập nhật kết quả thực hiện thành công!')
        return super().form_valid(form)
    
    def get_success_url(self):
        return reverse('wp:extra_task_detail', kwargs={'pk': self.object.extra_task.pk})
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Sửa kết quả thực hiện'
        context['task'] = self.object.extra_task
        return context


class ExtraTaskResultDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    """Xóa kết quả ngoài chương trình"""
    model = ExtraTaskResult
    template_name = 'wp/extra_results/delete.html'
    permission_required = 'wp.delete_extrataskresult'
    
    def get_success_url(self):
        return reverse('wp:extra_task_detail', kwargs={'pk': self.object.extra_task.pk})
    
    def delete(self, request, *args, **kwargs):
        messages.success(request, 'Xóa kết quả thực hiện thành công!')
        return super().delete(request, *args, **kwargs)


# ==================== Report Views ====================

class ReportListView(LoginRequiredMixin, PermissionRequiredMixin, TemplateView):
    """Danh sách báo cáo"""
    template_name = 'wp/reports/list.html'
    permission_required = 'wp.view_workprogram'


class ProgramReportView(LoginRequiredMixin, PermissionRequiredMixin, TemplateView):
    """Báo cáo chương trình công tác"""
    template_name = 'wp/reports/program.html'
    permission_required = 'wp.view_workprogram'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Lấy tham số lọc
        department_id = self.request.GET.get('department')
        period_type = self.request.GET.get('period_type')
        year = self.request.GET.get('year')
        month = self.request.GET.get('month')
        quarter = self.request.GET.get('quarter')
        
        # Query programs
        programs = WorkProgram.objects.select_related('department').prefetch_related('tasks')
        
        if department_id:
            programs = programs.filter(department_id=department_id)
        if period_type:
            programs = programs.filter(period_type=period_type)
        if year:
            programs = programs.filter(year=year)
        if month:
            programs = programs.filter(month=month)
        if quarter:
            programs = programs.filter(quarter=quarter)
        
        context['programs'] = programs
        context['departments'] = Department.objects.filter(is_active=True)
        context['selected_department'] = department_id
        context['selected_period_type'] = period_type
        context['selected_year'] = year
        context['selected_month'] = month
        context['selected_quarter'] = quarter
        
        return context


class ResultReportView(LoginRequiredMixin, PermissionRequiredMixin, TemplateView):
    """Báo cáo kết quả thực hiện"""
    template_name = 'wp/reports/result.html'
    permission_required = 'wp.view_workprogram'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Lấy tham số lọc
        department_id = self.request.GET.get('department')
        year = self.request.GET.get('year')
        month = self.request.GET.get('month')
        quarter = self.request.GET.get('quarter')
        
        # Query tasks with results
        tasks = WorkTask.objects.select_related(
            'work_program', 'work_category', 'assignee'
        ).prefetch_related('results')
        
        if department_id:
            tasks = tasks.filter(work_program__department_id=department_id)
        if year:
            tasks = tasks.filter(work_program__year=year)
        if month:
            tasks = tasks.filter(work_program__month=month)
        if quarter:
            tasks = tasks.filter(work_program__quarter=quarter)
        
        # Extra tasks
        extra_tasks = ExtraProgramTask.objects.select_related(
            'department', 'work_category', 'assignee'
        ).prefetch_related('results')
        
        if department_id:
            extra_tasks = extra_tasks.filter(department_id=department_id)
        if year:
            extra_tasks = extra_tasks.filter(year=year)
        if month:
            extra_tasks = extra_tasks.filter(month=month)
        if quarter:
            extra_tasks = extra_tasks.filter(quarter=quarter)
        
        context['tasks'] = tasks
        context['extra_tasks'] = extra_tasks
        context['departments'] = Department.objects.filter(is_active=True)
        context['selected_department'] = department_id
        context['selected_year'] = year
        context['selected_month'] = month
        context['selected_quarter'] = quarter
        
        return context


class StatisticsReportView(LoginRequiredMixin, PermissionRequiredMixin, TemplateView):
    """Báo cáo thống kê"""
    template_name = 'wp/reports/statistics.html'
    permission_required = 'wp.view_workprogram'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Lấy tham số lọc
        year = self.request.GET.get('year', timezone.now().year)
        
        # Thống kê theo phòng ban
        departments = Department.objects.filter(is_active=True)
        dept_stats = []
        
        for dept in departments:
            # Công việc trong chương trình
            tasks = WorkTask.objects.filter(
                work_program__department=dept,
                work_program__year=year
            )
            
            total_tasks = tasks.count()
            completed_tasks = tasks.filter(
                results__completion_status__in=['completed_on_time', 'completed_late']
            ).distinct().count()
            
            # Công việc ngoài chương trình
            extra_tasks = ExtraProgramTask.objects.filter(
                department=dept,
                year=year
            )
            
            total_extra = extra_tasks.count()
            completed_extra = extra_tasks.filter(
                results__completion_status__in=['completed_on_time', 'completed_late']
            ).distinct().count()
            
            # Thống kê theo cấp độ
            level_stats = {}
            for level in [1, 2, 3]:
                level_tasks = tasks.filter(work_category__level=level)
                level_completed = level_tasks.filter(
                    results__completion_status__in=['completed_on_time', 'completed_late']
                ).distinct().count()
                
                level_stats[f'level_{level}'] = {
                    'total': level_tasks.count(),
                    'completed': level_completed
                }
            
            dept_stats.append({
                'department': dept,
                'total_tasks': total_tasks,
                'completed_tasks': completed_tasks,
                'total_extra': total_extra,
                'completed_extra': completed_extra,
                'level_stats': level_stats,
                'completion_rate': round((completed_tasks / total_tasks * 100) if total_tasks > 0 else 0, 2)
            })
        
        context['dept_stats'] = dept_stats
        context['selected_year'] = year
        context['years'] = range(2020, timezone.now().year + 2)
        
        return context


class ExportProgramReportView(LoginRequiredMixin, PermissionRequiredMixin, View):
    """Export báo cáo chương trình công tác"""
    permission_required = 'wp.view_workprogram'
    
    def get(self, request):
        from openpyxl import Workbook
        from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
        
        # Lấy tham số lọc
        department_id = request.GET.get('department')
        year = request.GET.get('year')
        
        # Query programs
        programs = WorkProgram.objects.select_related('department').prefetch_related('tasks')
        
        if department_id:
            programs = programs.filter(department_id=department_id)
        if year:
            programs = programs.filter(year=year)
        
        # Tạo workbook
        wb = Workbook()
        ws = wb.active
        ws.title = "Chương trình công tác"
        
        # Header
        headers = ['STT', 'Mã CT', 'Tên chương trình', 'Phòng ban', 'Kỳ', 'Năm', 'Số công việc', 'Trạng thái']
        ws.append(headers)
        
        # Style header
        header_fill = PatternFill(start_color='366092', end_color='366092', fill_type='solid')
        header_font = Font(bold=True, color='FFFFFF')
        
        for cell in ws[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal='center', vertical='center')
        
        # Data
        for idx, program in enumerate(programs, 1):
            period = ''
            if program.period_type == 'month':
                period = f"Tháng {program.month}"
            elif program.period_type == 'quarter':
                period = f"Quý {program.quarter}"
            else:
                period = "Năm"
            
            ws.append([
                idx,
                program.code,
                program.name,
                program.department.name,
                period,
                program.year,
                program.get_total_tasks(),
                program.get_status_display()
            ])
        
        # Auto width
        for column in ws.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(cell.value)
                except:
                    pass
            adjusted_width = (max_length + 2)
            ws.column_dimensions[column_letter].width = adjusted_width
        
        # Response
        response = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = f'attachment; filename=chuong_trinh_cong_tac_{year}.xlsx'
        wb.save(response)
        
        return response


class ExportResultReportView(LoginRequiredMixin, PermissionRequiredMixin, View):
    """Export báo cáo kết quả thực hiện"""
    permission_required = 'wp.view_workprogram'
    
    def get(self, request):
        from openpyxl import Workbook
        from openpyxl.styles import Font, Alignment, PatternFill
        
        # Lấy tham số lọc
        department_id = request.GET.get('department')
        year = request.GET.get('year')
        
        # Query tasks
        tasks = WorkTask.objects.select_related(
            'work_program', 'work_category', 'assignee'
        ).prefetch_related('results')
        
        if department_id:
            tasks = tasks.filter(work_program__department_id=department_id)
        if year:
            tasks = tasks.filter(work_program__year=year)
        
        # Tạo workbook
        wb = Workbook()
        ws = wb.active
        ws.title = "Kết quả thực hiện"
        
        # Header
        headers = ['STT', 'Danh mục', 'Nội dung', 'Người thực hiện', 'Hạn hoàn thành', 'Kết quả', 'Trạng thái']
        ws.append(headers)
        
        # Style header
        header_fill = PatternFill(start_color='366092', end_color='366092', fill_type='solid')
        header_font = Font(bold=True, color='FFFFFF')
        
        for cell in ws[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal='center', vertical='center')
        
        # Data
        for idx, task in enumerate(tasks, 1):
            latest_result = task.get_latest_result()
            result_content = latest_result.content if latest_result else ''
            result_status = latest_result.get_completion_status_display() if latest_result else 'Chưa có kết quả'
            
            ws.append([
                idx,
                task.work_category.name,
                task.content,
                task.assignee.full_name if task.assignee else '',
                task.deadline.strftime('%d/%m/%Y'),
                result_content,
                result_status
            ])
        
        # Auto width
        for column in ws.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(cell.value)
                except:
                    pass
            adjusted_width = (max_length + 2)
            ws.column_dimensions[column_letter].width = adjusted_width
        
        # Response
        response = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = f'attachment; filename=ket_qua_thuc_hien_{year}.xlsx'
        wb.save(response)
        
        return response

# Thêm vào cuối file wp/views.py

from django.http import HttpResponse
from .utils.excel_export import (
    ProgramExporter, DepartmentReportExporter, 
    PeriodReportExporter, SummaryReportExporter
)

# Thêm method export vào các view có sẵn

class WorkProgramDetailView(LoginRequiredMixin, DetailView):
    model = WorkProgram
    template_name = 'wp/programs/detail.html'
    context_object_name = 'program'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['tasks'] = self.object.tasks.select_related(
            'work_category', 'director', 'assignee'
        ).prefetch_related('results').order_by('order', 'id')
        return context
    
    def get(self, request, *args, **kwargs):
        """Handle export request"""
        if request.GET.get('export') == 'excel':
            self.object = self.get_object()
            exporter = ProgramExporter()
            return exporter.export_program_detail(self.object)
        return super().get(request, *args, **kwargs)


class DepartmentReportView(LoginRequiredMixin, TemplateView):
    template_name = 'wp/reports/department.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Get filters
        selected_year = self.request.GET.get('year', timezone.now().year)
        selected_department = self.request.GET.get('department')
        period_type = self.request.GET.get('period_type')
        
        # Base queryset
        programs = WorkProgram.objects.filter(year=selected_year)
        
        if selected_department:
            programs = programs.filter(department_id=selected_department)
        
        if period_type:
            programs = programs.filter(period_type=period_type)
        
        # Calculate statistics by department
        departments = Department.objects.all()
        department_stats = []
        
        for dept in departments:
            dept_programs = programs.filter(department=dept)
            tasks = WorkTask.objects.filter(work_program__in=dept_programs)
            
            total_programs = dept_programs.count()
            total_tasks = tasks.count()
            
            completed_tasks = 0
            in_progress_tasks = 0
            overdue_tasks = 0
            
            for task in tasks:
                has_completed = task.results.filter(completion_status='completed').exists()
                if has_completed:
                    completed_tasks += 1
                elif task.results.exists():
                    in_progress_tasks += 1
                
                if task.is_overdue():
                    overdue_tasks += 1
            
            completion_rate = round(
                (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0,
                2
            )
            
            if total_tasks > 0:  # Only include departments with tasks
                department_stats.append({
                    'department_name': dept.name,
                    'total_programs': total_programs,
                    'total_tasks': total_tasks,
                    'completed_tasks': completed_tasks,
                    'in_progress_tasks': in_progress_tasks,
                    'overdue_tasks': overdue_tasks,
                    'completion_rate': completion_rate
                })
        
        # Overall statistics
        all_tasks = WorkTask.objects.filter(work_program__in=programs)
        total_programs = programs.count()
        total_tasks = all_tasks.count()
        
        completed_count = 0
        in_progress_count = 0
        overdue_count = 0
        not_started_count = 0
        
        for task in all_tasks:
            has_completed = task.results.filter(completion_status='completed').exists()
            if has_completed:
                completed_count += 1
            elif task.results.exists():
                in_progress_count += 1
            else:
                not_started_count += 1
            
            if task.is_overdue():
                overdue_count += 1
        
        context.update({
            'departments': departments,
            'selected_year': selected_year,
            'selected_department': selected_department,
            'period_type': period_type,
            'years': range(2020, timezone.now().year + 2),
            'department_stats': department_stats,
            'total_programs': total_programs,
            'total_tasks': total_tasks,
            'completed_tasks': completed_count,
            'in_progress_tasks': in_progress_count,
            'overdue_tasks': overdue_count,
            'not_started_tasks': not_started_count,
            'completion_rate': round(
                (completed_count / total_tasks * 100) if total_tasks > 0 else 0,
                2
            )
        })
        
        return context
    
    def get(self, request, *args, **kwargs):
        """Handle export request"""
        if request.GET.get('export') == 'excel':
            context = self.get_context_data()
            
            filters = {
                'year': context['selected_year'],
                'department': Department.objects.get(id=context['selected_department']).name 
                    if context['selected_department'] else 'Tất cả',
                'period_type': context['period_type'] or 'Tất cả'
            }
            
            exporter = DepartmentReportExporter()
            return exporter.export_report(context['department_stats'], filters)
        
        return super().get(request, *args, **kwargs)


class PeriodReportView(LoginRequiredMixin, TemplateView):
    template_name = 'wp/reports/period.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Get filters
        selected_year = self.request.GET.get('year', timezone.now().year)
        period_type = self.request.GET.get('period_type', 'month')
        selected_month = self.request.GET.get('month')
        selected_quarter = self.request.GET.get('quarter')
        
        # Base queryset
        programs = WorkProgram.objects.filter(
            year=selected_year,
            period_type=period_type
        ).select_related('department')
        
        if period_type == 'month' and selected_month:
            programs = programs.filter(month=selected_month)
        elif period_type == 'quarter' and selected_quarter:
            programs = programs.filter(quarter=selected_quarter)
        
        # Calculate period statistics
        period_stats = []
        
        if period_type == 'month':
            periods = range(1, 13) if not selected_month else [int(selected_month)]
        elif period_type == 'quarter':
            periods = range(1, 5) if not selected_quarter else [int(selected_quarter)]
        else:
            periods = [selected_year]
        
        for period in periods:
            if period_type == 'month':
                period_programs = programs.filter(month=period)
            elif period_type == 'quarter':
                period_programs = programs.filter(quarter=period)
            else:
                period_programs = programs
            
            tasks = WorkTask.objects.filter(work_program__in=period_programs)
            total_programs = period_programs.count()
            total_tasks = tasks.count()
            
            if total_tasks > 0:
                completed_tasks = sum(
                    1 for task in tasks 
                    if task.results.filter(completion_status='completed').exists()
                )
                in_progress_tasks = sum(
                    1 for task in tasks 
                    if task.results.exists() and not task.results.filter(completion_status='completed').exists()
                )
                overdue_tasks = sum(1 for task in tasks if task.is_overdue())
                
                completion_rate = round(
                    (completed_tasks / total_tasks * 100),
                    2
                )
                
                stat = {
                    'period_type': period_type,
                    'year': selected_year,
                    'total_programs': total_programs,
                    'total_tasks': total_tasks,
                    'completed_tasks': completed_tasks,
                    'in_progress_tasks': in_progress_tasks,
                    'overdue_tasks': overdue_tasks,
                    'completion_rate': completion_rate
                }
                
                if period_type == 'month':
                    stat['month'] = period
                elif period_type == 'quarter':
                    stat['quarter'] = period
                
                period_stats.append(stat)
        
        context.update({
            'selected_year': selected_year,
            'period_type': period_type,
            'selected_month': selected_month,
            'selected_quarter': selected_quarter,
            'years': range(2020, timezone.now().year + 2),
            'period_stats': period_stats,
            'programs': programs
        })
        
        return context
    
    def get(self, request, *args, **kwargs):
        """Handle export request"""
        if request.GET.get('export') == 'excel':
            context = self.get_context_data()
            
            filters = {
                'year': context['selected_year'],
                'period_type': context['period_type'],
                'period_type_display': dict([
                    ('month', 'Tháng'),
                    ('quarter', 'Quý'),
                    ('year', 'Năm')
                ]).get(context['period_type'])
            }
            
            exporter = PeriodReportExporter()
            return exporter.export_report(
                context['programs'],
                context['period_stats'],
                filters
            )
        
        return super().get(request, *args, **kwargs)


class SummaryReportView(LoginRequiredMixin, TemplateView):
    template_name = 'wp/reports/summary.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Get filters
        selected_year = self.request.GET.get('year', timezone.now().year)
        selected_department = self.request.GET.get('department')
        status_filter = self.request.GET.get('status')
        
        # Base queryset
        programs = WorkProgram.objects.filter(year=selected_year)
        
        if selected_department:
            programs = programs.filter(department_id=selected_department)
        
        if status_filter:
            programs = programs.filter(status=status_filter)
        
        # Overall statistics
        total_programs = programs.count()
        all_tasks = WorkTask.objects.filter(work_program__in=programs)
        total_tasks = all_tasks.count()
        
        completed_tasks = sum(
            1 for task in all_tasks 
            if task.results.filter(completion_status='completed').exists()
        )
        overdue_tasks = sum(1 for task in all_tasks if task.is_overdue())
        
        completion_rate = round(
            (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0,
            2
        )
        
        # Category statistics
        categories = WorkCategory.objects.filter(is_active=True)
        category_stats = []
        
        for category in categories:
            cat_tasks = all_tasks.filter(work_category=category)
            total = cat_tasks.count()
            
            if total > 0:
                completed = sum(
                    1 for task in cat_tasks 
                    if task.results.filter(completion_status='completed').exists()
                )
                in_progress = sum(
                    1 for task in cat_tasks 
                    if task.results.exists() and not task.results.filter(completion_status='completed').exists()
                )
                overdue = sum(1 for task in cat_tasks if task.is_overdue())
                
                category_stats.append({
                    'name': f"{category.code} - {category.name}",
                    'total': total,
                    'completed': completed,
                    'in_progress': in_progress,
                    'overdue': overdue,
                    'rate': round((completed / total * 100), 2)
                })
        
        # Department statistics
        departments = Department.objects.all()
        department_stats = []
        
        for dept in departments:
            dept_programs = programs.filter(department=dept)
            dept_tasks = all_tasks.filter(work_program__department=dept)
            total = dept_tasks.count()
            
            if total > 0:
                completed = sum(
                    1 for task in dept_tasks 
                    if task.results.filter(completion_status='completed').exists()
                )
                in_progress = sum(
                    1 for task in dept_tasks 
                    if task.results.exists() and not task.results.filter(completion_status='completed').exists()
                )
                overdue = sum(1 for task in dept_tasks if task.is_overdue())
                not_started = total - completed - in_progress
                
                department_stats.append({
                    'department_name': dept.name,
                    'total_programs': dept_programs.count(),
                    'total_tasks': total,
                    'completed_tasks': completed,
                    'in_progress_tasks': in_progress,
                    'overdue_tasks': overdue,
                    'not_started_tasks': not_started,
                    'completion_rate': round((completed / total * 100), 2)
                })
        
        # Sort departments by completion rate
        department_stats.sort(key=lambda x: x['completion_rate'], reverse=True)
        top_departments = department_stats[:5]
        bottom_departments = department_stats[-5:]
        
        # Department distribution for chart
        department_distribution = [
            {'name': dept['department_name'], 'total': dept['total_tasks']}
            for dept in department_stats
        ]
        
        # Monthly trend data
        monthly_total = []
        monthly_completed = []
        
        for month in range(1, 13):
            month_programs = programs.filter(period_type='month', month=month)
            month_tasks = all_tasks.filter(work_program__in=month_programs)
            monthly_total.append(month_tasks.count())
            
            month_completed = sum(
                1 for task in month_tasks 
                if task.results.filter(completion_status='completed').exists()
            )
            monthly_completed.append(month_completed)
        
        context.update({
            'selected_year': selected_year,
            'selected_department': selected_department,
            'status': status_filter,
            'years': range(2020, timezone.now().year + 2),
            'departments': departments,
            'total_programs': total_programs,
            'total_tasks': total_tasks,
            'completed_tasks': completed_tasks,
            'overdue_tasks': overdue_tasks,
            'completion_rate': completion_rate,
            'category_stats': category_stats,
            'department_stats': department_stats,
            'top_departments': top_departments,
            'bottom_departments': bottom_departments,
            'department_distribution': department_distribution,
            'monthly_total': monthly_total,
            'monthly_completed': monthly_completed
        })
        
        return context
    
    def get(self, request, *args, **kwargs):
        """Handle export request"""
        if request.GET.get('export') == 'excel':
            context = self.get_context_data()
            
            data = {
                'total_programs': context['total_programs'],
                'total_tasks': context['total_tasks'],
                'completed_tasks': context['completed_tasks'],
                'completion_rate': context['completion_rate'],
                'category_stats': context['category_stats'],
                'department_stats': context['department_stats']
            }
            
            exporter = SummaryReportExporter()
            return exporter.export_report(data)
        
        return super().get(request, *args, **kwargs)

######################################################
######## bổ sung

@login_required
@permission_required('wp.can_approve_program', raise_exception=True)
@require_POST
def approve_program(request, pk):
    """Approve a work program"""
    program = get_object_or_404(WorkProgram, pk=pk)
    
    if program.status != 'pending':
        messages.error(request, 'Chỉ có thể phê duyệt chương trình đang chờ phê duyệt.')
        return redirect('wp:program_detail', pk=pk)
    
    program.status = 'approved'
    program.approved_by = request.user
    program.approved_at = timezone.now()
    program.approval_note = request.POST.get('note', '')
    program.save()
    
    messages.success(request, f'Đã phê duyệt chương trình "{program.name}"')
    
    # Send notification to creator
    if program.created_by and program.created_by.email:
        send_mail(
            subject=f'Chương trình "{program.name}" đã được phê duyệt',
            message=f'Chương trình công tác "{program.name}" của bạn đã được phê duyệt bởi {request.user.get_full_name()}.\n\nGhi chú: {program.approval_note}',
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[program.created_by.email],
            fail_silently=True,
        )
    
    return redirect('wp:program_detail', pk=pk)


@login_required
@permission_required('wp.can_approve_program', raise_exception=True)
@require_POST
def reject_program(request, pk):
    """Reject a work program"""
    program = get_object_or_404(WorkProgram, pk=pk)
    
    if program.status != 'pending':
        messages.error(request, 'Chỉ có thể từ chối chương trình đang chờ phê duyệt.')
        return redirect('wp:program_detail', pk=pk)
    
    note = request.POST.get('note', '').strip()
    if not note:
        messages.error(request, 'Vui lòng nhập lý do từ chối.')
        return redirect('wp:program_detail', pk=pk)
    
    program.status = 'rejected'
    program.approved_by = request.user
    program.approved_at = timezone.now()
    program.approval_note = note
    program.save()
    
    messages.warning(request, f'Đã từ chối chương trình "{program.name}"')
    
    # Send notification to creator
    if program.created_by and program.created_by.email:
        send_mail(
            subject=f'Chương trình "{program.name}" đã bị từ chối',
            message=f'Chương trình công tác "{program.name}" của bạn đã bị từ chối bởi {request.user.get_full_name()}.\n\nLý do: {note}',
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[program.created_by.email],
            fail_silently=True,
        )
    
    return redirect('wp:program_detail', pk=pk)


@login_required
@require_POST
def submit_program(request, pk):
    """Submit program for approval"""
    program = get_object_or_404(WorkProgram, pk=pk)
    
    # Check permission
    if program.created_by != request.user and not request.user.has_perm('wp.change_workprogram'):
        messages.error(request, 'Bạn không có quyền thực hiện thao tác này.')
        return redirect('wp:program_detail', pk=pk)
    
    if program.status != 'draft':
        messages.error(request, 'Chỉ có thể gửi phê duyệt chương trình ở trạng thái nháp.')
        return redirect('wp:program_detail', pk=pk)
    
    # Check if program has tasks
    if program.tasks.count() == 0:
        messages.error(request, 'Chương trình phải có ít nhất 1 công việc trước khi gửi phê duyệt.')
        return redirect('wp:program_detail', pk=pk)
    
    program.status = 'pending'
    program.save()
    
    messages.success(request, f'Đã gửi chương trình "{program.name}" để phê duyệt.')
    
    # Send notification to approvers
    approvers = User.objects.filter(
        is_active=True,
        groups__permissions__codename='can_approve_program'
    ).distinct()
    
    for approver in approvers:
        if approver.email:
            send_mail(
                subject=f'Chương trình mới cần phê duyệt: "{program.name}"',
                message=f'Chương trình công tác "{program.name}" từ {program.department.name} đang chờ phê duyệt.\n\nNgười tạo: {program.created_by.get_full_name()}\nKỳ: {program.get_period_display()}',
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[approver.email],
                fail_silently=True,
            )
    
    return redirect('wp:program_detail', pk=pk)


@login_required
def delete_program(request, pk):
    """Delete a work program"""
    program = get_object_or_404(WorkProgram, pk=pk)
    
    # Check permission
    if program.created_by != request.user and not request.user.has_perm('wp.delete_workprogram'):
        messages.error(request, 'Bạn không có quyền xóa chương trình này.')
        return redirect('wp:program_detail', pk=pk)
    
    if program.status not in ['draft', 'rejected']:
        messages.error(request, 'Chỉ có thể xóa chương trình ở trạng thái nháp hoặc bị từ chối.')
        return redirect('wp:program_detail', pk=pk)
    
    if request.method == 'POST':
        program_name = program.name
        program.delete()
        messages.success(request, f'Đã xóa chương trình "{program_name}"')
        return redirect('wp:program_list')
    
    return redirect('wp:program_detail', pk=pk)


@login_required
def task_create(request, program_id):
    """Create a new task"""
    program = get_object_or_404(WorkProgram, pk=program_id)
    
    # Check permission
    if program.created_by != request.user and not request.user.has_perm('wp.add_worktask'):
        messages.error(request, 'Bạn không có quyền thêm công việc.')
        return redirect('wp:program_detail', pk=program_id)
    
    if program.status not in ['draft', 'rejected']:
        messages.error(request, 'Chỉ có thể thêm công việc cho chương trình ở trạng thái nháp hoặc bị từ chối.')
        return redirect('wp:program_detail', pk=program_id)
    
    if request.method == 'POST':
        form = WorkTaskForm(request.POST)
        if form.is_valid():
            task = form.save(commit=False)
            task.work_program = program
            task.created_by = request.user
            task.save()
            messages.success(request, 'Đã thêm công việc mới.')
            return redirect('wp:program_detail', pk=program_id)
    else:
        form = WorkTaskForm()
    
    context = {
        'form': form,
        'program': program,
        'title': 'Thêm công việc mới'
    }
    return render(request, 'wp/tasks/form.html', context)


@login_required
def task_update(request, pk):
    """Update a task"""
    task = get_object_or_404(WorkTask, pk=pk)
    program = task.work_program
    
    # Check permission
    if program.created_by != request.user and not request.user.has_perm('wp.change_worktask'):
        messages.error(request, 'Bạn không có quyền sửa công việc này.')
        return redirect('wp:program_detail', pk=program.pk)
    
    if program.status not in ['draft', 'rejected']:
        messages.error(request, 'Chỉ có thể sửa công việc cho chương trình ở trạng thái nháp hoặc bị từ chối.')
        return redirect('wp:program_detail', pk=program.pk)
    
    if request.method == 'POST':
        form = WorkTaskForm(request.POST, instance=task)
        if form.is_valid():
            form.save()
            messages.success(request, 'Đã cập nhật công việc.')
            return redirect('wp:program_detail', pk=program.pk)
    else:
        form = WorkTaskForm(instance=task)
    
    context = {
        'form': form,
        'task': task,
        'program': program,
        'title': 'Sửa công việc'
    }
    return render(request, 'wp/tasks/form.html', context)


@login_required
def task_delete(request, pk):
    """Delete a task"""
    task = get_object_or_404(WorkTask, pk=pk)
    program = task.work_program
    
    # Check permission
    if program.created_by != request.user and not request.user.has_perm('wp.delete_worktask'):
        messages.error(request, 'Bạn không có quyền xóa công việc này.')
        return redirect('wp:program_detail', pk=program.pk)
    
    if program.status not in ['draft', 'rejected']:
        messages.error(request, 'Chỉ có thể xóa công việc cho chương trình ở trạng thái nháp hoặc bị từ chối.')
        return redirect('wp:program_detail', pk=program.pk)
    
    if request.method == 'POST':
        task.delete()
        messages.success(request, 'Đã xóa công việc.')
    
    return redirect('wp:program_detail', pk=program.pk)


@login_required
def result_create(request, task_id):
    """Create a task result"""
    task = get_object_or_404(WorkTask, pk=task_id)
    
    # Check if user is assignee or has permission
    if task.assignee != request.user and not request.user.has_perm('wp.add_taskresult'):
        messages.error(request, 'Bạn không có quyền báo cáo kết quả cho công việc này.')
        return redirect('wp:program_detail', pk=task.work_program.pk)
    
    if request.method == 'POST':
        form = TaskResultForm(request.POST, request.FILES)
        if form.is_valid():
            result = form.save(commit=False)
            result.work_task = task
            result.created_by = request.user
            result.save()
            form.save_m2m()  # Save coordinators
            messages.success(request, 'Đã thêm kết quả thực hiện.')
            return redirect('wp:program_detail', pk=task.work_program.pk)
    else:
        # Pre-fill executor with current user
        form = TaskResultForm(initial={'executor': request.user})
    
    context = {
        'form': form,
        'task': task,
        'title': 'Báo cáo kết quả'
    }
    return render(request, 'wp/results/form.html', context)


@login_required
def result_update(request, pk):
    """Update a task result"""
    result = get_object_or_404(TaskResult, pk=pk)
    task = result.work_task
    
    # Check permission
    if result.created_by != request.user and not request.user.has_perm('wp.change_taskresult'):
        messages.error(request, 'Bạn không có quyền sửa kết quả này.')
        return redirect('wp:program_detail', pk=task.work_program.pk)
    
    if request.method == 'POST':
        form = TaskResultForm(request.POST, request.FILES, instance=result)
        if form.is_valid():
            form.save()
            messages.success(request, 'Đã cập nhật kết quả thực hiện.')
            return redirect('wp:program_detail', pk=task.work_program.pk)
    else:
        form = TaskResultForm(instance=result)
    
    context = {
        'form': form,
        'result': result,
        'task': task,
        'title': 'Sửa kết quả'
    }
    return render(request, 'wp/results/form.html', context)


@login_required
def result_delete(request, pk):
    """Delete a task result"""
    result = get_object_or_404(TaskResult, pk=pk)
    task = result.work_task
    
    # Check permission
    if result.created_by != request.user and not request.user.has_perm('wp.delete_taskresult'):
        messages.error(request, 'Bạn không có quyền xóa kết quả này.')
        return redirect('wp:program_detail', pk=task.work_program.pk)
    
    if request.method == 'POST':
        result.delete()
        messages.success(request, 'Đã xóa kết quả thực hiện.')
    
    return redirect('wp:program_detail', pk=task.work_program.pk)


@login_required
def extra_task_list(request):
    """List extra program tasks"""
    # Get filters
    selected_year = request.GET.get('year', timezone.now().year)
    selected_department = request.GET.get('department')
    selected_month = request.GET.get('month')
    selected_quarter = request.GET.get('quarter')
    
    # Base queryset
    tasks = ExtraProgramTask.objects.select_related(
        'department', 'work_category', 'director', 'assignee', 'created_by'
    ).filter(year=selected_year)
    
    if selected_department:
        tasks = tasks.filter(department_id=selected_department)
    
    if selected_month:
        tasks = tasks.filter(month=selected_month)
    
    if selected_quarter:
        tasks = tasks.filter(quarter=selected_quarter)
    
    # Order by
    tasks = tasks.order_by('-year', 'order', 'id')
    
    # Pagination
    paginator = Paginator(tasks, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'selected_year': selected_year,
        'selected_department': selected_department,
        'selected_month': selected_month,
        'selected_quarter': selected_quarter,
        'departments': Department.objects.all(),
        'years': range(2020, timezone.now().year + 2),
    }
    return render(request, 'wp/extra_tasks/list.html', context)


@login_required
def extra_task_create(request):
    """Create an extra program task"""
    if request.method == 'POST':
        form = ExtraProgramTaskForm(request.POST)
        if form.is_valid():
            task = form.save(commit=False)
            task.created_by = request.user
            task.save()
            messages.success(request, 'Đã thêm công việc ngoài chương trình.')
            return redirect('wp:extra_task_list')
    else:
        form = ExtraProgramTaskForm()
    
    context = {
        'form': form,
        'title': 'Thêm công việc ngoài chương trình'
    }
    return render(request, 'wp/extra_tasks/form.html', context)


@login_required
def extra_task_update(request, pk):
    """Update an extra program task"""
    task = get_object_or_404(ExtraProgramTask, pk=pk)
    
    # Check permission
    if task.created_by != request.user and not request.user.has_perm('wp.change_extraprogramtask'):
        messages.error(request, 'Bạn không có quyền sửa công việc này.')
        return redirect('wp:extra_task_list')
    
    if request.method == 'POST':
        form = ExtraProgramTaskForm(request.POST, instance=task)
        if form.is_valid():
            form.save()
            messages.success(request, 'Đã cập nhật công việc.')
            return redirect('wp:extra_task_list')
    else:
        form = ExtraProgramTaskForm(instance=task)
    
    context = {
        'form': form,
        'task': task,
        'title': 'Sửa công việc ngoài chương trình'
    }
    return render(request, 'wp/extra_tasks/form.html', context)


@login_required
def extra_task_delete(request, pk):
    """Delete an extra program task"""
    task = get_object_or_404(ExtraProgramTask, pk=pk)
    
    # Check permission
    if task.created_by != request.user and not request.user.has_perm('wp.delete_extraprogramtask'):
        messages.error(request, 'Bạn không có quyền xóa công việc này.')
        return redirect('wp:extra_task_list')
    
    if request.method == 'POST':
        task.delete()
        messages.success(request, 'Đã xóa công việc.')
    
    return redirect('wp:extra_task_list')


@login_required
def extra_result_create(request, task_id):
    """Create an extra task result"""
    task = get_object_or_404(ExtraProgramTask, pk=task_id)
    
    # Check if user is assignee or has permission
    if task.assignee != request.user and not request.user.has_perm('wp.add_extrataskresult'):
        messages.error(request, 'Bạn không có quyền báo cáo kết quả cho công việc này.')
        return redirect('wp:extra_task_list')
    
    if request.method == 'POST':
        form = ExtraTaskResultForm(request.POST, request.FILES)
        if form.is_valid():
            result = form.save(commit=False)
            result.extra_task = task
            result.created_by = request.user
            result.save()
            form.save_m2m()
            messages.success(request, 'Đã thêm kết quả thực hiện.')
            return redirect('wp:extra_task_list')
    else:
        form = ExtraTaskResultForm(initial={'executor': request.user})
    
    context = {
        'form': form,
        'task': task,
        'title': 'Báo cáo kết quả'
    }
    return render(request, 'wp/extra_results/form.html', context)


# API views for AJAX requests
@login_required
def api_get_categories(request):
    """Get categories by parent"""
    parent_id = request.GET.get('parent_id')
    
    if parent_id:
        categories = WorkCategory.objects.filter(parent_id=parent_id, is_active=True)
    else:
        categories = WorkCategory.objects.filter(parent__isnull=True, is_active=True)
    
    data = [
        {
            'id': cat.id,
            'code': cat.code,
            'name': cat.name,
            'has_children': cat.children.filter(is_active=True).exists()
        }
        for cat in categories
    ]
    
    return JsonResponse({'categories': data})


@login_required
def api_task_reorder(request):
    """Reorder tasks"""
    if request.method == 'POST':
        import json
        data = json.loads(request.body)
        task_orders = data.get('orders', [])
        
        for item in task_orders:
            task_id = item.get('id')
            order = item.get('order')
            try:
                task = WorkTask.objects.get(pk=task_id)
                task.order = order
                task.save(update_fields=['order'])
            except WorkTask.DoesNotExist:
                pass
        
        return JsonResponse({'success': True})
    
    return JsonResponse({'success': False}, status=400)

# Extra Result Views
@login_required
@permission_required('wp.add_extrataskresult', raise_exception=True)
def extra_result_create(request, task_id):
    """Create result for extra task"""
    extra_task = get_object_or_404(ExtraProgramTask, pk=task_id)
    
    if request.method == 'POST':
        form = ExtraTaskResultForm(request.POST, request.FILES)
        if form.is_valid():
            result = form.save(commit=False)
            result.extra_task = extra_task
            result.created_by = request.user
            result.save()
            form.save_m2m()  # Save many-to-many relationships
            
            messages.success(request, 'Đã thêm kết quả công việc phát sinh.')
            return redirect('wp:extra_task_list')
    else:
        form = ExtraTaskResultForm(initial={
            'extra_task': extra_task,
            'executor': extra_task.assignee
        })
    
    context = {
        'form': form,
        'extra_task': extra_task,
        'title': 'Thêm kết quả công việc phát sinh'
    }
    return render(request, 'wp/extra_results/form.html', context)


@login_required
@permission_required('wp.change_extrataskresult', raise_exception=True)
def extra_result_update(request, pk):
    """Update extra task result"""
    result = get_object_or_404(ExtraTaskResult, pk=pk)
    
    if request.method == 'POST':
        form = ExtraTaskResultForm(request.POST, request.FILES, instance=result)
        if form.is_valid():
            form.save()
            messages.success(request, 'Đã cập nhật kết quả công việc phát sinh.')
            return redirect('wp:extra_task_list')
    else:
        form = ExtraTaskResultForm(instance=result)
    
    context = {
        'form': form,
        'extra_task': result.extra_task,
        'title': 'Sửa kết quả công việc phát sinh'
    }
    return render(request, 'wp/extra_results/form.html', context)


@login_required
@permission_required('wp.delete_extrataskresult', raise_exception=True)
def extra_result_delete(request, pk):
    """Delete extra task result"""
    result = get_object_or_404(ExtraTaskResult, pk=pk)
    
    if request.method == 'POST':
        result.delete()
        messages.success(request, 'Đã xóa kết quả công việc phát sinh.')
        return redirect('wp:extra_task_list')
    
    context = {
        'object': result
    }
    return render(request, 'wp/extra_results/delete.html', context)