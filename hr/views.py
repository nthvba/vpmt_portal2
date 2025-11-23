from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.utils.decorators import method_decorator
from django.views.generic import CreateView, UpdateView
from django.contrib import messages
from django.db.models import Q, Count, Sum
from django.http import HttpResponse, JsonResponse
from django.utils import timezone
from django.core.paginator import Paginator
from django.urls import reverse_lazy
from datetime import date, timedelta, datetime
from rest_framework import viewsets, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
import csv
from io import BytesIO
from openpyxl import Workbook
from core.middleware import AuditLogMiddleware
from django import forms

from .models import (
    Department, Position, Employee, LeaveType, 
    LeaveRequest, EmployeeDocument, LeaveBalance
)
from .forms import (
    DepartmentForm, PositionForm, EmployeeForm, LeaveTypeForm,
    LeaveRequestForm, LeaveApprovalForm, EmployeeDocumentForm,
    EmployeeSearchForm, LeaveRequestSearchForm
)
from .serializers import (
    DepartmentSerializer, PositionSerializer, EmployeeSerializer,
    LeaveTypeSerializer, LeaveRequestSerializer, EmployeeDocumentSerializer
)
from .filters import EmployeeFilter, LeaveRequestFilter


# Dashboard
@login_required
def hr_dashboard(request):
    """HR Dashboard"""
    context = {
        'total_employees': Employee.objects.filter(is_active=True).count(),
        'total_departments': Department.objects.filter(is_active=True).count(),
        'total_positions': Position.objects.filter(is_active=True).count(),
        'pending_leaves': LeaveRequest.objects.filter(status='pending').count(),
        
        # Employees on leave this week
        'employees_on_leave_week': get_employees_on_leave_this_week(),
        
        # Employees on leave this month
        'employees_on_leave_month': get_employees_on_leave_this_month(),
        
        # Birthdays this week
        'birthdays_this_week': get_birthdays_this_week(),
        
        # Birthdays this month
        'birthdays_this_month': get_birthdays_this_month(),
        
        # Recent leave requests
        'recent_leave_requests': LeaveRequest.objects.select_related(
            'employee', 'leave_type'
        ).order_by('-created_at')[:10],
        
        # Department statistics
        'department_stats': Department.objects.filter(is_active=True).annotate(
            employee_count=Count('employees', filter=Q(employees__is_active=True))
        ).order_by('-employee_count')[:10],
    }
    return render(request, 'hr/dashboard.html', context)


def get_employees_on_leave_this_week():
    """Get employees on leave this week"""
    today = date.today()
    week_start = today - timedelta(days=today.weekday())
    week_end = week_start + timedelta(days=6)
    
    return LeaveRequest.objects.filter(
        status='approved',
        start_date__lte=week_end,
        end_date__gte=week_start
    ).select_related('employee', 'leave_type')


def get_employees_on_leave_this_month():
    """Get employees on leave this month"""
    today = date.today()
    month_start = date(today.year, today.month, 1)
    if today.month == 12:
        month_end = date(today.year + 1, 1, 1) - timedelta(days=1)
    else:
        month_end = date(today.year, today.month + 1, 1) - timedelta(days=1)
    
    return LeaveRequest.objects.filter(
        status='approved',
        start_date__lte=month_end,
        end_date__gte=month_start
    ).select_related('employee', 'leave_type')


def get_birthdays_this_week():
    """Get employees with birthdays this week"""
    today = date.today()
    week_start = today - timedelta(days=today.weekday())
    week_end = week_start + timedelta(days=6)
    
    employees = Employee.objects.filter(
        is_active=True,
        date_of_birth__isnull=False
    )
    
    birthdays = []
    for emp in employees:
        birthday_this_year = date(today.year, emp.date_of_birth.month, emp.date_of_birth.day)
        if week_start <= birthday_this_year <= week_end:
            birthdays.append(emp)
    
    return birthdays


def get_birthdays_this_month():
    """Get employees with birthdays this month"""
    today = date.today()
    
    return Employee.objects.filter(
        is_active=True,
        date_of_birth__month=today.month
    ).order_by('date_of_birth__day')


# Department Views
@login_required
@permission_required('hr.view_department', raise_exception=True)
def department_list(request):
    """List all departments"""
    departments = Department.objects.select_related('parent', 'manager').annotate(
        employee_count=Count('employees', filter=Q(employees__is_active=True))
    )
    
    # Search
    search = request.GET.get('search', '')
    if search:
        departments = departments.filter(
            Q(code__icontains=search) |
            Q(name__icontains=search) |
            Q(description__icontains=search)
        )
    
    # Filter by active status
    is_active = request.GET.get('is_active', '')
    if is_active:
        departments = departments.filter(is_active=is_active == '1')
    
    # Pagination
    paginator = Paginator(departments, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'search': search,
        'is_active': is_active,
    }
    return render(request, 'hr/departments/list.html', context)


@login_required
@permission_required('hr.view_department', raise_exception=True)
def department_detail(request, pk):
    """Department detail"""
    department = get_object_or_404(Department, pk=pk)
    employees = department.employees.filter(is_active=True).select_related('position')
    
    context = {
        'department': department,
        'employees': employees,
    }
    return render(request, 'hr/departments/detail.html', context)


@login_required
@permission_required('hr.add_department', raise_exception=True)
def department_create(request):
    """Create department"""
    if request.method == 'POST':
        form = DepartmentForm(request.POST)
        if form.is_valid():
            department = form.save(commit=False)
            department.created_by = request.user
            department.save()
            messages.success(request, f'Đã tạo phòng ban {department.name} thành công!')
            return redirect('hr:department_detail', pk=department.pk)
    else:
        form = DepartmentForm()
    
    context = {
        'form': form,
        'title': 'Tạo phòng ban mới',
    }
    return render(request, 'hr/departments/form.html', context)


@login_required
@permission_required('hr.change_department', raise_exception=True)
def department_edit(request, pk):
    """Edit department"""
    department = get_object_or_404(Department, pk=pk)
    
    if request.method == 'POST':
        form = DepartmentForm(request.POST, instance=department)
        if form.is_valid():
            form.save()
            messages.success(request, f'Đã cập nhật phòng ban {department.name} thành công!')
            return redirect('hr:department_detail', pk=department.pk)
    else:
        form = DepartmentForm(instance=department)
    
    context = {
        'form': form,
        'department': department,
        'title': 'Chỉnh sửa phòng ban',
    }
    return render(request, 'hr/departments/form.html', context)


@login_required
@permission_required('hr.delete_department', raise_exception=True)
def department_delete(request, pk):
    """Delete department"""
    department = get_object_or_404(Department, pk=pk)
    
    if request.method == 'POST':
        department_name = department.name
        try:
            department.delete()
            messages.success(request, f'Đã xóa phòng ban {department_name} thành công!')
            return redirect('hr:department_list')
        except Exception as e:
            messages.error(request, f'Không thể xóa phòng ban: {str(e)}')
            return redirect('hr:department_detail', pk=pk)
    
    context = {
        'department': department,
    }
    return render(request, 'hr/departments/delete.html', context)


# Position Views
@login_required
@permission_required('hr.view_position', raise_exception=True)
def position_list(request):
    """List all positions"""
    positions = Position.objects.annotate(
        employee_count=Count('employees', filter=Q(employees__is_active=True))
    )
    
    # Search
    search = request.GET.get('search', '')
    if search:
        positions = positions.filter(
            Q(code__icontains=search) |
            Q(name__icontains=search) |
            Q(description__icontains=search)
        )
    
    # Filter by active status
    is_active = request.GET.get('is_active', '')
    if is_active:
        positions = positions.filter(is_active=is_active == '1')
    
    # Pagination
    paginator = Paginator(positions, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'search': search,
        'is_active': is_active,
    }
    return render(request, 'hr/positions/list.html', context)


@login_required
@permission_required('hr.view_position', raise_exception=True)
def position_detail(request, pk):
    """Position detail"""
    position = get_object_or_404(Position, pk=pk)
    employees = position.employees.filter(is_active=True).select_related('department')
    
    context = {
        'position': position,
        'employees': employees,
    }
    return render(request, 'hr/positions/detail.html', context)


@login_required
@permission_required('hr.add_position', raise_exception=True)
def position_create(request):
    """Create position"""
    if request.method == 'POST':
        form = PositionForm(request.POST)
        if form.is_valid():
            position = form.save(commit=False)
            position.created_by = request.user
            position.save()
            messages.success(request, f'Đã tạo chức vụ {position.name} thành công!')
            return redirect('hr:position_detail', pk=position.pk)
    else:
        form = PositionForm()
    
    context = {
        'form': form,
        'title': 'Tạo chức vụ mới',
    }
    return render(request, 'hr/positions/form.html', context)


@login_required
@permission_required('hr.change_position', raise_exception=True)
def position_edit(request, pk):
    """Edit position"""
    position = get_object_or_404(Position, pk=pk)
    
    if request.method == 'POST':
        form = PositionForm(request.POST, instance=position)
        if form.is_valid():
            form.save()
            messages.success(request, f'Đã cập nhật chức vụ {position.name} thành công!')
            return redirect('hr:position_detail', pk=position.pk)
    else:
        form = PositionForm(instance=position)
    
    context = {
        'form': form,
        'position': position,
        'title': 'Chỉnh sửa chức vụ',
    }
    return render(request, 'hr/positions/form.html', context)


@login_required
@permission_required('hr.delete_position', raise_exception=True)
def position_delete(request, pk):
    """Delete position"""
    position = get_object_or_404(Position, pk=pk)
    
    if request.method == 'POST':
        position_name = position.name
        try:
            position.delete()
            messages.success(request, f'Đã xóa chức vụ {position_name} thành công!')
            return redirect('hr:position_list')
        except Exception as e:
            messages.error(request, f'Không thể xóa chức vụ: {str(e)}')
            return redirect('hr:position_detail', pk=pk)
    
    context = {
        'position': position,
    }
    return render(request, 'hr/positions/delete.html', context)


# Employee Views
@login_required
@permission_required('hr.view_employee', raise_exception=True)
def employee_list(request):
    """List all employees"""
    employees = Employee.objects.select_related('user', 'department', 'position')
    
    # Apply filters
    form = EmployeeSearchForm(request.GET)
    if form.is_valid():
        search = form.cleaned_data.get('search')
        if search:
            employees = employees.filter(
                Q(employee_code__icontains=search) |
                Q(full_name__icontains=search) |
                Q(phone__icontains=search) |
                Q(personal_email__icontains=search)
            )
        
        department = form.cleaned_data.get('department')
        if department:
            employees = employees.filter(department=department)
        
        position = form.cleaned_data.get('position')
        if position:
            employees = employees.filter(position=position)
        
        is_active = form.cleaned_data.get('is_active')
        if is_active:
            employees = employees.filter(is_active=is_active == '1')
    
    # Pagination
    paginator = Paginator(employees, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'form': form,
    }
    return render(request, 'hr/employees/list.html', context)


@login_required
@permission_required('hr.view_employee', raise_exception=True)
def employee_detail(request, pk):
    """Employee detail"""
    employee = get_object_or_404(Employee.objects.select_related(
        'user', 'department', 'position'
    ), pk=pk)
    
    # Get leave requests
    leave_requests = employee.leave_requests.select_related('leave_type').order_by('-created_at')[:10]
    
    # Get documents
    documents = employee.documents.order_by('-created_at')[:10]
    
    context = {
        'employee': employee,
        'leave_requests': leave_requests,
        'documents': documents,
    }
    return render(request, 'hr/employees/detail.html', context)


@login_required
@permission_required('hr.add_employee', raise_exception=True)
def employee_create(request):
    """Create employee"""
    if request.method == 'POST':
        form = EmployeeForm(request.POST, request.FILES, request=request)
        if form.is_valid():
            employee = form.save(commit=False)
            employee.created_by = request.user
            employee.save()
            messages.success(request, f'Đã tạo nhân viên {employee.full_name} thành công!')
            return redirect('hr:employee_detail', pk=employee.pk)
    else:
        form = EmployeeForm(request=request)
    
    context = {
        'form': form,
        'title': 'Tạo nhân viên mới',
    }
    return render(request, 'hr/employees/form.html', context)


@login_required
@permission_required('hr.change_employee', raise_exception=True)
def employee_edit(request, pk):
    """Edit employee"""
    employee = get_object_or_404(Employee, pk=pk)
    
    if request.method == 'POST':
        form = EmployeeForm(request.POST, request.FILES, instance=employee, request=request)
        if form.is_valid():
            form.save()
            messages.success(request, f'Đã cập nhật nhân viên {employee.full_name} thành công!')
            return redirect('hr:employee_detail', pk=employee.pk)
    else:
        form = EmployeeForm(instance=employee, request=request)
    
    context = {
        'form': form,
        'employee': employee,
        'title': 'Chỉnh sửa nhân viên',
    }
    return render(request, 'hr/employees/form.html', context)


@login_required
@permission_required('hr.delete_employee', raise_exception=True)
def employee_delete(request, pk):
    """Delete employee"""
    employee = get_object_or_404(Employee, pk=pk)
    
    if request.method == 'POST':
        employee_name = employee.full_name
        user = employee.user
        try:
            employee.delete()
            user.delete()
            messages.success(request, f'Đã xóa nhân viên {employee_name} thành công!')
            return redirect('hr:employee_list')
        except Exception as e:
            messages.error(request, f'Không thể xóa nhân viên: {str(e)}')
            return redirect('hr:employee_detail', pk=pk)
    
    context = {
        'employee': employee,
    }
    return render(request, 'hr/employees/delete.html', context)


""" @login_required
@permission_required('hr.view_employee', raise_exception=True)
def employee_documents(request, pk):
    
    employee = get_object_or_404(Employee, pk=pk)
    
    if request.method == 'POST':
        form = EmployeeDocumentForm(request.POST, request.FILES)
        if form.is_valid():
            document = form.save(commit=False)
            document.employee = employee
            document.created_by = request.user
            document.save()
            messages.success(request, 'Đã thêm tài liệu thành công!')
            return redirect('hr:employee_documents', pk=pk)
    else:
        form = EmployeeDocumentForm(initial={'employee': employee})
        form.fields['employee'].widget = forms.HiddenInput()
    
    documents = employee.documents.order_by('-created_at')
    
    context = {
        'employee': employee,
        'documents': documents,
        'form': form,
    }
    return render(request, 'hr/employees/documents.html', context)
 """
@login_required
def employee_documents(request, employee_pk):
    """Danh sách tài liệu của nhân viên"""
    employee = get_object_or_404(Employee, pk=employee_pk)
    documents = employee.documents.all().order_by('-uploaded_at')
    
    # Phân loại tài liệu theo loại
    document_types = {}
    for doc in documents:
        doc_type = doc.get_document_type_display()
        if doc_type not in document_types:
            document_types[doc_type] = []
        document_types[doc_type].append(doc)
    
    context = {
        'employee': employee,
        'documents': documents,
        'document_types': document_types,
    }
    
    return render(request, 'hr/employees/documents.html', context)


@login_required
@permission_required('hr.add_employeedocument', raise_exception=True)
def document_upload(request, employee_pk):
    """Upload tài liệu cho nhân viên"""
    employee = get_object_or_404(Employee, pk=employee_pk)
    
    if request.method == 'POST':
        form = EmployeeDocumentForm(request.POST, request.FILES)
        if form.is_valid():
            document = form.save(commit=False)
            document.employee = employee
            document.uploaded_by = request.user
            document.save()
            
            messages.success(request, 'Tải lên tài liệu thành công!')
            return redirect('hr:employee_documents', employee_pk=employee.pk)
    else:
        form = EmployeeDocumentForm()
    
    context = {
        'form': form,
        'employee': employee,
    }
    
    return render(request, 'hr/employees/document_upload.html', context)


@login_required
@permission_required('hr.change_employeedocument', raise_exception=True)
def document_update(request, pk):
    """Cập nhật thông tin tài liệu"""
    document = get_object_or_404(EmployeeDocument, pk=pk)
    employee = document.employee
    
    if request.method == 'POST':
        form = EmployeeDocumentForm(request.POST, request.FILES, instance=document)
        if form.is_valid():
            # Nếu có file mới được upload, xóa file cũ
            if 'file' in request.FILES:
                # Xóa file cũ
                if document.file:
                    import os
                    if os.path.isfile(document.file.path):
                        os.remove(document.file.path)
            
            form.save()
            messages.success(request, 'Cập nhật tài liệu thành công!')
            return redirect('hr:employee_documents', employee_pk=employee.pk)
    else:
        form = EmployeeDocumentForm(instance=document)
    
    context = {
        'form': form,
        'document': document,
        'employee': employee,
    }
    
    return render(request, 'hr/employees/document_update.html', context)


@login_required
@permission_required('hr.delete_employeedocument', raise_exception=True)
def document_delete(request, pk):
    """Xóa tài liệu"""
    document = get_object_or_404(EmployeeDocument, pk=pk)
    employee = document.employee
    
    if request.method == 'POST':
        # Xóa file vật lý
        if document.file:
            import os
            if os.path.isfile(document.file.path):
                os.remove(document.file.path)
        
        document.delete()
        messages.success(request, 'Xóa tài liệu thành công!')
        return redirect('hr:employee_documents', employee_pk=employee.pk)
    
    context = {
        'document': document,
        'employee': employee,
    }
    
    return render(request, 'hr/employees/document_delete.html', context)


@login_required
def document_download(request, pk):
    """Tải xuống tài liệu"""
    document = get_object_or_404(EmployeeDocument, pk=pk)
    
    # Kiểm tra quyền: chỉ HR hoặc chính nhân viên đó mới được tải
    if not (request.user.has_perm('hr.view_employeedocument') or 
            document.employee.user == request.user):
        messages.error(request, 'Bạn không có quyền tải tài liệu này!')
        return redirect('hr:dashboard')
    
    if document.file:
        import os
        from django.http import FileResponse
        
        file_path = document.file.path
        if os.path.exists(file_path):
            response = FileResponse(open(file_path, 'rb'))
            response['Content-Disposition'] = f'attachment; filename="{document.file.name}"'
            return response
        else:
            messages.error(request, 'File không tồn tại!')
            return redirect('hr:employee_documents', employee_pk=document.employee.pk)
    else:
        messages.error(request, 'Tài liệu không có file đính kèm!')
        return redirect('hr:employee_documents', employee_pk=document.employee.pk)

# Leave Request Views
@login_required
@permission_required('hr.view_leaverequest', raise_exception=True)
def leave_request_list(request):
    """List all leave requests"""
    leave_requests = LeaveRequest.objects.select_related(
        'employee', 'leave_type', 'approved_by'
    )
    
    # Apply filters
    form = LeaveRequestSearchForm(request.GET)
    if form.is_valid():
        search = form.cleaned_data.get('search')
        if search:
            leave_requests = leave_requests.filter(
                Q(employee__full_name__icontains=search) |
                Q(reason__icontains=search)
            )
        
        leave_type = form.cleaned_data.get('leave_type')
        if leave_type:
            leave_requests = leave_requests.filter(leave_type=leave_type)
        
        status = form.cleaned_data.get('status')
        if status:
            leave_requests = leave_requests.filter(status=status)
        
        start_date = form.cleaned_data.get('start_date')
        if start_date:
            leave_requests = leave_requests.filter(start_date__gte=start_date)
        
        end_date = form.cleaned_data.get('end_date')
        if end_date:
            leave_requests = leave_requests.filter(end_date__lte=end_date)
    
    # Pagination
    paginator = Paginator(leave_requests, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'form': form,
    }
    return render(request, 'hr/leave_requests/list.html', context)


@login_required
@permission_required('hr.view_leaverequest', raise_exception=True)
def leave_request_detail(request, pk):
    """Leave request detail"""
    leave_request = get_object_or_404(LeaveRequest.objects.select_related(
        'employee', 'leave_type', 'approved_by'
    ), pk=pk)
    
    context = {
        'leave_request': leave_request,
    }
    return render(request, 'hr/leave_requests/detail.html', context)


@login_required
@permission_required('hr.add_leaverequest', raise_exception=True)
def leave_request_create(request):
    """Create leave request"""
    if request.method == 'POST':
        form = LeaveRequestForm(request.POST, request.FILES, request=request)
        if form.is_valid():
            leave_request = form.save(commit=False)
            leave_request.created_by = request.user
            leave_request.save()
            messages.success(request, 'Đã tạo đơn xin nghỉ phép thành công!')
            return redirect('hr:leave_request_detail', pk=leave_request.pk)
    else:
        form = LeaveRequestForm(request=request)
    
    context = {
        'form': form,
        'title': 'Tạo đơn xin nghỉ phép',
    }
    return render(request, 'hr/leave_requests/form.html', context)


@login_required
@permission_required('hr.change_leaverequest', raise_exception=True)
def leave_request_edit(request, pk):
    """Edit leave request"""
    leave_request = get_object_or_404(LeaveRequest, pk=pk)
    
    # Only allow editing pending requests
    if leave_request.status != 'pending':
        messages.error(request, 'Chỉ có thể chỉnh sửa đơn đang chờ duyệt!')
        return redirect('hr:leave_request_detail', pk=pk)
    
    if request.method == 'POST':
        form = LeaveRequestForm(request.POST, request.FILES, instance=leave_request, request=request)
        if form.is_valid():
            form.save()
            messages.success(request, 'Đã cập nhật đơn xin nghỉ phép thành công!')
            return redirect('hr:leave_request_detail', pk=leave_request.pk)
    else:
        form = LeaveRequestForm(instance=leave_request, request=request)
    
    context = {
        'form': form,
        'leave_request': leave_request,
        'title': 'Chỉnh sửa đơn xin nghỉ phép',
    }
    return render(request, 'hr/leave_requests/form.html', context)


@login_required
@permission_required('hr.delete_leaverequest', raise_exception=True)
def leave_request_delete(request, pk):
    """Delete leave request"""
    leave_request = get_object_or_404(LeaveRequest, pk=pk)
    
    if request.method == 'POST':
        try:
            leave_request.delete()
            messages.success(request, 'Đã xóa đơn xin nghỉ phép thành công!')
            return redirect('hr:leave_request_list')
        except Exception as e:
            messages.error(request, f'Không thể xóa đơn: {str(e)}')
            return redirect('hr:leave_request_detail', pk=pk)
    
    context = {
        'leave_request': leave_request,
    }
    return render(request, 'hr/leave_requests/delete.html', context)


@login_required
@permission_required('hr.change_leaverequest', raise_exception=True)
def leave_request_approve(request, pk):
    """Approve/Reject leave request"""
    leave_request = get_object_or_404(LeaveRequest, pk=pk)
    
    # Only allow approving pending requests
    if leave_request.status != 'pending':
        messages.error(request, 'Đơn này đã được xử lý!')
        return redirect('hr:leave_request_detail', pk=pk)
    
    if request.method == 'POST':
        form = LeaveApprovalForm(request.POST, instance=leave_request)
        if form.is_valid():
            status = form.cleaned_data['status']
            note = form.cleaned_data['approval_note']
            
            if status == 'approved':
                leave_request.approve(request.user, note)
                messages.success(request, 'Đã phê duyệt đơn xin nghỉ phép!')
            else:
                leave_request.reject(request.user, note)
                messages.success(request, 'Đã từ chối đơn xin nghỉ phép!')
            
            return redirect('hr:leave_request_detail', pk=pk)
    else:
        form = LeaveApprovalForm()
    
    context = {
        'form': form,
        'leave_request': leave_request,
    }
    return render(request, 'hr/leave_requests/approve.html', context)

@login_required
@permission_required('hr.change_leaverequest', raise_exception=True)
def leave_request_reject(request, pk):
    """Từ chối đơn nghỉ phép"""
    leave_request = get_object_or_404(LeaveRequest, pk=pk)
    
    if request.method == 'POST':
        if leave_request.status == 'pending':
            leave_request.status = 'rejected'
            leave_request.approved_by = request.user
            leave_request.approved_at = timezone.now()
            leave_request.approval_notes = request.POST.get('approval_notes', '')
            leave_request.save()
            
            messages.success(request, f'Đã từ chối đơn nghỉ phép của {leave_request.employee.get_full_name()}')
        else:
            messages.warning(request, 'Đơn nghỉ phép này đã được xử lý trước đó')
        
        return redirect('hr:leave_request_detail', pk=pk)
    
    return render(request, 'hr/leave_requests/reject.html', {
        'leave_request': leave_request
    })


@login_required
@permission_required('hr.change_leaverequest', raise_exception=True)
def leave_request_cancel(request, pk):
    """Cancel leave request"""
    leave_request = get_object_or_404(LeaveRequest, pk=pk)
    
    if leave_request.status != 'pending':
        messages.error(request, 'Chỉ có thể hủy đơn đang chờ duyệt!')
        return redirect('hr:leave_request_detail', pk=pk)
    
    leave_request.cancel()
    messages.success(request, 'Đã hủy đơn xin nghỉ phép!')
    return redirect('hr:leave_request_detail', pk=pk)


# Reports
@login_required
@permission_required('hr.view_employee', raise_exception=True)
def reports_index(request):
    """Reports index"""
    context = {
        'total_employees': Employee.objects.filter(is_active=True).count(),
        'total_departments': Department.objects.filter(is_active=True).count(),
        'total_positions': Position.objects.filter(is_active=True).count(),
        'total_leaves': LeaveRequest.objects.filter(status='approved').count(),
    }
    return render(request, 'hr/reports/index.html', context)


@login_required
@permission_required('hr.view_employee', raise_exception=True)
def employee_report(request):
    """Employee report"""
    employees = Employee.objects.select_related('department', 'position')
    
    # Filters
    department_id = request.GET.get('department')
    if department_id:
        employees = employees.filter(department_id=department_id)
    
    position_id = request.GET.get('position')
    if position_id:
        employees = employees.filter(position_id=position_id)
    
    is_active = request.GET.get('is_active')
    if is_active:
        employees = employees.filter(is_active=is_active == '1')
    
    # Statistics
    stats = {
        'total': employees.count(),
        'by_department': employees.values('department__name').annotate(count=Count('id')).order_by('-count'),
        'by_position': employees.values('position__name').annotate(count=Count('id')).order_by('-count'),
        'by_gender': employees.values('gender').annotate(count=Count('id')),
    }
    
    context = {
        'employees': employees,
        'stats': stats,
        'departments': Department.objects.filter(is_active=True),
        'positions': Position.objects.filter(is_active=True),
    }
    return render(request, 'hr/reports/employee_report.html', context)


@login_required
@permission_required('hr.view_leaverequest', raise_exception=True)
def leave_report(request):
    """Leave report"""
    leave_requests = LeaveRequest.objects.select_related('employee', 'leave_type')
    
    # Filters
    year = request.GET.get('year', timezone.now().year)
    leave_requests = leave_requests.filter(start_date__year=year)
    
    month = request.GET.get('month')
    if month:
        leave_requests = leave_requests.filter(start_date__month=month)
    
    department_id = request.GET.get('department')
    if department_id:
        leave_requests = leave_requests.filter(employee__department_id=department_id)
    
    status = request.GET.get('status')
    if status:
        leave_requests = leave_requests.filter(status=status)
    
    # Statistics
    stats = {
        'total': leave_requests.count(),
        'total_days': leave_requests.aggregate(total=Sum('total_days'))['total'] or 0,
        'by_type': leave_requests.values('leave_type__name').annotate(
            count=Count('id'),
            total_days=Sum('total_days')
        ).order_by('-count'),
        'by_status': leave_requests.values('status').annotate(count=Count('id')),
        'by_department': leave_requests.values('employee__department__name').annotate(
            count=Count('id'),
            total_days=Sum('total_days')
        ).order_by('-count'),
    }
    
    context = {
        'leave_requests': leave_requests,
        'stats': stats,
        'departments': Department.objects.filter(is_active=True),
        'year': year,
        'month': month,
    }
    return render(request, 'hr/reports/leave_report.html', context)


@login_required
@permission_required('hr.view_employee', raise_exception=True)
def birthday_report(request):
    """Birthday report"""
    month = request.GET.get('month', timezone.now().month)
    
    employees = Employee.objects.filter(
        is_active=True,
        date_of_birth__month=month
    ).select_related('department', 'position').order_by('date_of_birth__day')
    
    context = {
        'employees': employees,
        'month': int(month),
    }
    return render(request, 'hr/reports/birthday_report.html', context)


@login_required
@permission_required('hr.view_employee', raise_exception=True)
def export_employees(request):
    """Export employees to Excel"""
    employees = Employee.objects.select_related('department', 'position').filter(is_active=True)
    
    # Create workbook
    wb = Workbook()
    ws = wb.active
    ws.title = "Danh sách nhân viên"
    
    # Headers
    headers = [
        'Mã NV', 'Họ và tên', 'Giới tính', 'Ngày sinh', 'Điện thoại',
        'Email', 'Phòng ban', 'Chức vụ', 'Ngày vào làm', 'Lương cơ bản'
    ]
    ws.append(headers)
    
    # Data
    for emp in employees:
        ws.append([
            emp.employee_code,
            emp.full_name,
            emp.get_gender_display(),
            emp.date_of_birth.strftime('%d/%m/%Y') if emp.date_of_birth else '',
            emp.phone,
            emp.personal_email,
            emp.department.name,
            emp.position.name,
            emp.join_date.strftime('%d/%m/%Y'),
            float(emp.basic_salary),
        ])
    
    # Save to response
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = 'attachment; filename=danh_sach_nhan_vien.xlsx'
    wb.save(response)
    
    return response


@login_required
@permission_required('hr.view_leaverequest', raise_exception=True)
def export_leaves(request):
    """Export leave requests to Excel"""
    year = request.GET.get('year', timezone.now().year)
    leave_requests = LeaveRequest.objects.select_related(
        'employee', 'leave_type'
    ).filter(start_date__year=year)
    
    # Create workbook
    wb = Workbook()
    ws = wb.active
    ws.title = f"Nghỉ phép {year}"
    
    # Headers
    headers = [
        'Mã NV', 'Họ và tên', 'Phòng ban', 'Loại nghỉ phép',
        'Từ ngày', 'Đến ngày', 'Số ngày', 'Lý do', 'Trạng thái'
    ]
    ws.append(headers)
    
    # Data
    for leave in leave_requests:
        ws.append([
            leave.employee.employee_code,
            leave.employee.full_name,
            leave.employee.department.name,
            leave.leave_type.name,
            leave.start_date.strftime('%d/%m/%Y'),
            leave.end_date.strftime('%d/%m/%Y'),
            float(leave.total_days),
            leave.reason,
            leave.get_status_display(),
        ])
    
    # Save to response
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename=nghi_phep_{year}.xlsx'
    wb.save(response)
    
    return response


# API ViewSets
class DepartmentViewSet(viewsets.ModelViewSet):
    """Department API ViewSet"""
    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['code', 'name', 'description']
    ordering_fields = ['code', 'name', 'created_at']
    ordering = ['code']

    @action(detail=True, methods=['get'])
    def employees(self, request, pk=None):
        """Get employees in department"""
        department = self.get_object()
        employees = department.employees.filter(is_active=True)
        serializer = EmployeeSerializer(employees, many=True)
        return Response(serializer.data)


class PositionViewSet(viewsets.ModelViewSet):
    """Position API ViewSet"""
    queryset = Position.objects.all()
    serializer_class = PositionSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['code', 'name', 'description']
    ordering_fields = ['code', 'name', 'level', 'created_at']
    ordering = ['level', 'code']

    @action(detail=True, methods=['get'])
    def employees(self, request, pk=None):
        """Get employees with position"""
        position = self.get_object()
        employees = position.employees.filter(is_active=True)
        serializer = EmployeeSerializer(employees, many=True)
        return Response(serializer.data)


class EmployeeViewSet(viewsets.ModelViewSet):
    """Employee API ViewSet"""
    queryset = Employee.objects.select_related('user', 'department', 'position')
    serializer_class = EmployeeSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['employee_code', 'full_name', 'phone', 'personal_email']
    ordering_fields = ['employee_code', 'full_name', 'join_date', 'created_at']
    ordering = ['employee_code']

    @action(detail=True, methods=['get'])
    def leave_requests(self, request, pk=None):
        """Get employee leave requests"""
        employee = self.get_object()
        leave_requests = employee.leave_requests.all()
        serializer = LeaveRequestSerializer(leave_requests, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def birthdays_this_month(self, request):
        """Get employees with birthdays this month"""
        employees = get_birthdays_this_month()
        serializer = self.get_serializer(employees, many=True)
        return Response(serializer.data)


class LeaveTypeViewSet(viewsets.ModelViewSet):
    """Leave Type API ViewSet"""
    queryset = LeaveType.objects.all()
    serializer_class = LeaveTypeSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['code', 'name']
    ordering_fields = ['code', 'name', 'created_at']
    ordering = ['code']


class LeaveRequestViewSet(viewsets.ModelViewSet):
    """Leave Request API ViewSet"""
    queryset = LeaveRequest.objects.select_related('employee', 'leave_type', 'approved_by')
    serializer_class = LeaveRequestSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['employee__full_name', 'reason']
    ordering_fields = ['start_date', 'created_at']
    ordering = ['-created_at']

    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        """Approve leave request"""
        leave_request = self.get_object()
        note = request.data.get('note', '')
        leave_request.approve(request.user, note)
        serializer = self.get_serializer(leave_request)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        """Reject leave request"""
        leave_request = self.get_object()
        note = request.data.get('note', '')
        leave_request.reject(request.user, note)
        serializer = self.get_serializer(leave_request)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """Cancel leave request"""
        leave_request = self.get_object()
        leave_request.cancel()
        serializer = self.get_serializer(leave_request)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def pending(self, request):
        """Get pending leave requests"""
        leave_requests = self.queryset.filter(status='pending')
        serializer = self.get_serializer(leave_requests, many=True)
        return Response(serializer.data)

""" class EmployeeCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    model = Employee
    form_class = EmployeeForm
    template_name = 'hr/employees/form.html'
    permission_required = 'hr.add_employee'
    success_url = reverse_lazy('hr:employee_list')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Thêm nhân viên mới'
        return context
    
    def form_valid(self, form):
        form.instance.created_by = self.request.user
        response = super().form_valid(form)
        
        # Log action
        AuditLogMiddleware.log_action(
            user=self.request.user,
            action='create',
            obj=self.object,
            changes={
                'employee_code': self.object.employee_code,
                'full_name': self.object.full_name,
                'department': str(self.object.department),
                'position': str(self.object.position),
            },
            request=self.request
        )
        
        messages.success(self.request, 'Thêm nhân viên thành công!')
        return response """
        
""" class EmployeeUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    model = Employee
    form_class = EmployeeForm
    template_name = 'hr/employees/form.html'
    permission_required = 'hr.change_employee'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Cập nhật thông tin nhân viên'
        return context
    
    def form_valid(self, form):
        # Get old values before saving
        old_obj = Employee.objects.get(pk=self.object.pk)
        changes = {}
        
        for field in form.changed_data:
            old_value = getattr(old_obj, field)
            new_value = form.cleaned_data.get(field)
            changes[field] = {
                'old': str(old_value),
                'new': str(new_value)
            }
        
        response = super().form_valid(form)
        
        # Log action
        if changes:
            AuditLogMiddleware.log_action(
                user=self.request.user,
                action='update',
                obj=self.object,
                changes=changes,
                request=self.request
            )
        
        messages.success(self.request, 'Cập nhật thông tin nhân viên thành công!')
        return response
    
    def get_success_url(self):
        return reverse_lazy('hr:employee_detail', kwargs={'pk': self.object.pk}) """

""" @method_decorator(login_required, name='dispatch')
@method_decorator(permission_required('hr.approve_leaverequest'), name='dispatch')
class LeaveRequestApproveView(View):
    def post(self, request, pk):
        leave_request = get_object_or_404(LeaveRequest, pk=pk)
        
        if leave_request.status != 'pending':
            messages.error(request, 'Đơn này đã được xử lý!')
            return redirect('hr:leave_request_detail', pk=pk)
        
        note = request.POST.get('note', '')
        
        leave_request.status = 'approved'
        leave_request.approved_by = request.user
        leave_request.approved_at = timezone.now()
        leave_request.approval_note = note
        leave_request.save()
        
        # Log action
        AuditLogMiddleware.log_action(
            user=request.user,
            action='approve',
            obj=leave_request,
            changes={
                'status': 'approved',
                'note': note
            },
            request=request
        )
        
        messages.success(request, 'Đã duyệt đơn xin nghỉ phép!')
        return redirect('hr:leave_request_detail', pk=pk) """

@login_required
def reports_index(request):
    """Trang tổng quan báo cáo"""
    from django.db.models import Count, Q
    from datetime import datetime, timedelta
    
    today = datetime.now().date()
    current_month = today.month
    next_month = (today.month % 12) + 1
    
    # Thống kê nhân viên - SỬA LẠI ĐÂY
    total_employees = Employee.objects.count()
    active_employees = Employee.objects.filter(is_active=True).count()  # Đổi từ status='active'
    
    # Thống kê nghỉ phép
    pending_leaves = LeaveRequest.objects.filter(status='pending').count()
    approved_leaves = LeaveRequest.objects.filter(status='approved').count()
    
    # Sinh nhật
    birthdays_this_month = Employee.objects.filter(
        date_of_birth__month=current_month
    ).count()
    birthdays_next_month = Employee.objects.filter(
        date_of_birth__month=next_month
    ).count()
    
    # Thống kê theo phòng ban
    department_stats = Department.objects.annotate(
        employee_count=Count('employees')
    ).order_by('-employee_count')
    
    # Tính phần trăm
    for dept in department_stats:
        dept.percentage = round((dept.employee_count / total_employees * 100), 1) if total_employees > 0 else 0
    
    # Thống kê theo chức vụ
    position_stats = Position.objects.annotate(
        employee_count=Count('employees')
    ).order_by('-employee_count')
    
    # Tính phần trăm
    for pos in position_stats:
        pos.percentage = round((pos.employee_count / total_employees * 100), 1) if total_employees > 0 else 0
    
    context = {
        'total_employees': total_employees,
        'active_employees': active_employees,
        'pending_leaves': pending_leaves,
        'approved_leaves': approved_leaves,
        'birthdays_this_month': birthdays_this_month,
        'birthdays_next_month': birthdays_next_month,
        'departments_count': Department.objects.count(),
        'department_stats': department_stats,
        'position_stats': position_stats,
    }
    
    return render(request, 'hr/reports/index.html', context)

@login_required
def employee_report(request):
    """Báo cáo nhân sự"""
    from django.db.models import Count, Q
    from datetime import datetime, timedelta
    
    # Thống kê tổng quan - SỬA LẠI ĐÂY
    total_employees = Employee.objects.count()
    active_employees = Employee.objects.filter(is_active=True).count()
    
    # Nhân viên đã nghỉ việc (có resignation_date)
    resigned_employees = Employee.objects.filter(
        resignation_date__isnull=False
    ).count()
    
    # Nhân viên đang nghỉ phép (có leave request được approved và đang trong thời gian nghỉ)
    today = datetime.now().date()
    on_leave_employees = LeaveRequest.objects.filter(
        status='approved',
        start_date__lte=today,
        end_date__gte=today
    ).values('employee').distinct().count()
    
    # Thống kê theo phòng ban
    department_details = []
    for dept in Department.objects.all():
        dept_employees = Employee.objects.filter(department=dept)
        total = dept_employees.count()
        active = dept_employees.filter(is_active=True).count()
        resigned = dept_employees.filter(resignation_date__isnull=False).count()
        percentage = round((total / total_employees * 100), 1) if total_employees > 0 else 0
        
        department_details.append({
            'name': dept.name,
            'total': total,
            'active': active,
            'on_leave': 0,  # Tính riêng nếu cần
            'resigned': resigned,
            'percentage': percentage
        })
    
    # Thống kê theo chức vụ
    position_details = []
    for pos in Position.objects.all():
        count = Employee.objects.filter(position=pos).count()
        percentage = round((count / total_employees * 100), 1) if total_employees > 0 else 0
        
        position_details.append({
            'name': pos.name,
            'level': pos.level,
            'count': count,
            'percentage': percentage
        })
    
    # Thống kê giới tính
    male_count = Employee.objects.filter(gender='male').count()
    female_count = Employee.objects.filter(gender='female').count()
    other_count = Employee.objects.filter(gender='other').count()
    male_percentage = round((male_count / total_employees * 100), 1) if total_employees > 0 else 0
    female_percentage = round((female_count / total_employees * 100), 1) if total_employees > 0 else 0
    other_percentage = round((other_count / total_employees * 100), 1) if total_employees > 0 else 0
    
    # Thống kê độ tuổi
    age_statistics = []
    age_ranges = [
        ('18-25', 18, 25),
        ('26-35', 26, 35),
        ('36-45', 36, 45),
        ('46-55', 46, 55),
        ('56+', 56, 100),
    ]
    
    for range_name, min_age, max_age in age_ranges:
        count = 0
        for emp in Employee.objects.filter(date_of_birth__isnull=False):
            age = (today - emp.date_of_birth).days // 365
            if min_age <= age <= max_age:
                count += 1
        
        percentage = round((count / total_employees * 100), 1) if total_employees > 0 else 0
        age_statistics.append({
            'range': range_name,
            'count': count,
            'percentage': percentage
        })
    
    # Nhân viên mới (3 tháng gần đây)
    three_months_ago = today - timedelta(days=90)
    new_employees = Employee.objects.filter(
        join_date__gte=three_months_ago
    ).order_by('-join_date')[:10]
    
    # Nhân viên nghỉ việc (3 tháng gần đây)
    resigned_list = Employee.objects.filter(
        resignation_date__gte=three_months_ago,
        resignation_date__isnull=False
    ).order_by('-resignation_date')[:10]
    
    # Dữ liệu cho biểu đồ
    department_labels = [dept['name'] for dept in department_details]
    department_data = [dept['total'] for dept in department_details]
    
    position_labels = [pos['name'] for pos in position_details]
    position_data = [pos['count'] for pos in position_details]
    
    age_labels = [stat['range'] for stat in age_statistics]
    age_data = [stat['count'] for stat in age_statistics]
    
    context = {
        'report_date': today,
        'total_employees': total_employees,
        'active_employees': active_employees,
        'on_leave_employees': on_leave_employees,
        'resigned_employees': resigned_employees,
        'department_details': department_details,
        'position_details': position_details,
        'male_count': male_count,
        'female_count': female_count,
        'other_count': other_count,
        'male_percentage': male_percentage,
        'female_percentage': female_percentage,
        'other_percentage': other_percentage,
        'age_statistics': age_statistics,
        'new_employees': new_employees,
        'resigned_list': resigned_list,
        'department_labels': department_labels,
        'department_data': department_data,
        'position_labels': position_labels,
        'position_data': position_data,
        'age_labels': age_labels,
        'age_data': age_data,
    }
    
    return render(request, 'hr/reports/employee_report.html', context)

@login_required
def leave_report(request):
    """Báo cáo nghỉ phép"""
    from django.db.models import Count, Sum, Q, Avg
    from datetime import datetime, timedelta
    
    today = datetime.now().date()
    current_year = today.year
    current_month = today.month
    
    # Lọc theo năm
    year = request.GET.get('year', current_year)
    try:
        year = int(year)
    except (ValueError, TypeError):
        year = current_year
    
    # Lọc theo tháng
    month = request.GET.get('month', '')
    if month:
        try:
            month = int(month)
        except (ValueError, TypeError):
            month = None
    else:
        month = None
    
    # Lọc theo phòng ban
    department_id = request.GET.get('department', '')
    if department_id:
        try:
            department_id = int(department_id)
        except (ValueError, TypeError):
            department_id = None
    else:
        department_id = None
    
    # Query cơ bản
    leave_requests = LeaveRequest.objects.filter(
        start_date__year=year
    )
    
    if month:
        leave_requests = leave_requests.filter(start_date__month=month)
    
    if department_id:
        leave_requests = leave_requests.filter(employee__department_id=department_id)
    
    # Thống kê tổng quan
    total_requests = leave_requests.count()
    approved_requests = leave_requests.filter(status='approved').count()
    pending_requests = leave_requests.filter(status='pending').count()
    rejected_requests = leave_requests.filter(status='rejected').count()
    
    # Tổng số ngày nghỉ
    total_days = 0
    for leave in leave_requests.filter(status='approved'):
        if leave.start_date and leave.end_date:
            days = (leave.end_date - leave.start_date).days + 1
            total_days += days
    
    # Thống kê theo loại phép
    leave_type_stats = []
    
    # Lấy các loại phép từ database thay vì hardcode
    for leave_type in LeaveType.objects.all():
        count = leave_requests.filter(leave_type_id=leave_type.id).count()
        approved = leave_requests.filter(leave_type_id=leave_type.id, status='approved').count()
        
        # Tính tổng số ngày
        days = 0
        for leave in leave_requests.filter(leave_type_id=leave_type.id, status='approved'):
            if leave.start_date and leave.end_date:
                days += (leave.end_date - leave.start_date).days + 1
        
        percentage = round((count / total_requests * 100), 1) if total_requests > 0 else 0
        
        leave_type_stats.append({
            'code': leave_type.id,
            'name': leave_type.name,
            'count': count,
            'approved': approved,
            'days': days,
            'percentage': percentage
        })
    
    # Thống kê theo phòng ban
    department_stats = []
    for dept in Department.objects.all():
        dept_requests = leave_requests.filter(employee__department=dept)
        count = dept_requests.count()
        approved = dept_requests.filter(status='approved').count()
        
        # Tính tổng số ngày
        days = 0
        for leave in dept_requests.filter(status='approved'):
            if leave.start_date and leave.end_date:
                days += (leave.end_date - leave.start_date).days + 1
        
        percentage = round((count / total_requests * 100), 1) if total_requests > 0 else 0
        
        department_stats.append({
            'id': dept.id,
            'name': dept.name,
            'count': count,
            'approved': approved,
            'days': days,
            'percentage': percentage
        })
    
    # Sắp xếp theo số lượng
    department_stats.sort(key=lambda x: x['count'], reverse=True)
    
    # Thống kê theo tháng (cho biểu đồ)
    monthly_stats = []
    for m in range(1, 13):
        month_requests = LeaveRequest.objects.filter(
            start_date__year=year,
            start_date__month=m
        )
        count = month_requests.count()
        approved = month_requests.filter(status='approved').count()
        
        monthly_stats.append({
            'month': m,
            'month_name': f'Tháng {m}',
            'count': count,
            'approved': approved
        })
    
    # Top 10 nhân viên nghỉ nhiều nhất
    top_employees = []
    employee_leave_counts = {}
    
    for leave in leave_requests.filter(status='approved'):
        emp_id = leave.employee.id
        if emp_id not in employee_leave_counts:
            employee_leave_counts[emp_id] = {
                'employee': leave.employee,
                'count': 0,
                'days': 0
            }
        
        employee_leave_counts[emp_id]['count'] += 1
        if leave.start_date and leave.end_date:
            days = (leave.end_date - leave.start_date).days + 1
            employee_leave_counts[emp_id]['days'] += days
    
    # Chuyển sang list và sắp xếp
    top_employees = sorted(
        employee_leave_counts.values(),
        key=lambda x: x['days'],
        reverse=True
    )[:10]
    
    # Phép năm còn lại
    leave_balances = LeaveBalance.objects.filter(
        year=year
    ).select_related('employee', 'employee__department')
    
    if department_id:
        leave_balances = leave_balances.filter(employee__department_id=department_id)
    
    # Tính tổng phép năm còn lại
    total_remaining = sum([lb.remaining_days for lb in leave_balances])
    total_used = sum([lb.used_days for lb in leave_balances])
    total_allocated = sum([lb.total_days for lb in leave_balances])
    
    # Danh sách năm để lọc
    years = range(current_year - 2, current_year + 2)
    
    # Danh sách phòng ban để lọc
    departments = Department.objects.all()
    
    # Dữ liệu cho biểu đồ
    leave_type_labels = [stat['name'] for stat in leave_type_stats]
    leave_type_data = [stat['count'] for stat in leave_type_stats]
    
    department_labels = [stat['name'] for stat in department_stats[:10]]  # Top 10
    department_data = [stat['count'] for stat in department_stats[:10]]
    
    monthly_labels = [stat['month_name'] for stat in monthly_stats]
    monthly_data = [stat['count'] for stat in monthly_stats]
    monthly_approved_data = [stat['approved'] for stat in monthly_stats]
    
    context = {
        'report_date': today,
        'year': year,
        'month': month,
        'department_id': department_id,
        'years': years,
        'departments': departments,
        'total_requests': total_requests,
        'approved_requests': approved_requests,
        'pending_requests': pending_requests,
        'rejected_requests': rejected_requests,
        'total_days': total_days,
        'leave_type_stats': leave_type_stats,
        'department_stats': department_stats,
        'monthly_stats': monthly_stats,
        'top_employees': top_employees,
        'leave_balances': leave_balances,
        'total_remaining': total_remaining,
        'total_used': total_used,
        'total_allocated': total_allocated,
        'leave_type_labels': leave_type_labels,
        'leave_type_data': leave_type_data,
        'department_labels': department_labels,
        'department_data': department_data,
        'monthly_labels': monthly_labels,
        'monthly_data': monthly_data,
        'monthly_approved_data': monthly_approved_data,
    }
    
    return render(request, 'hr/reports/leave_report.html', context)


@login_required
def birthday_report(request):
    """Báo cáo sinh nhật"""
    from datetime import datetime, timedelta
    import json
    
    today = datetime.now().date()
    current_month = today.month
    current_year = today.year
    
    # Lấy tháng được chọn
    selected_month = int(request.GET.get('month', current_month))
    department_id = request.GET.get('department')
    
    # Filter employees
    employees = Employee.objects.filter(is_active=True)
    if department_id:
        employees = employees.filter(department_id=department_id)
    
    # Sinh nhật hôm nay
    birthdays_today = employees.filter(
        date_of_birth__month=today.month,
        date_of_birth__day=today.day
    )
    
    # Sinh nhật tuần này (7 ngày tiếp theo)
    birthdays_this_week = []
    for i in range(1, 8):
        check_date = today + timedelta(days=i)
        week_birthdays = employees.filter(
            date_of_birth__month=check_date.month,
            date_of_birth__day=check_date.day
        )
        birthdays_this_week.extend(list(week_birthdays))
    
    # Sinh nhật tháng được chọn
    birthdays_this_month = employees.filter(
        date_of_birth__month=selected_month
    ).order_by('date_of_birth__day')
    
    # Sinh nhật tháng sau
    next_month = (selected_month % 12) + 1
    birthdays_next_month = employees.filter(
        date_of_birth__month=next_month
    ).order_by('date_of_birth__day')
    
    # Thống kê theo tháng
    monthly_birthday_data = []
    for month in range(1, 13):
        count = employees.filter(date_of_birth__month=month).count()
        monthly_birthday_data.append(count)
    
    # Tính tuổi cho mỗi nhân viên
    for emp in list(birthdays_today) + birthdays_this_week + list(birthdays_this_month) + list(birthdays_next_month):
        if emp.date_of_birth:
            emp.age = (today - emp.date_of_birth).days // 365
    
    context = {
        'today_birthdays': len(birthdays_today),
        'this_week_birthdays': len(birthdays_this_week),
        'this_month_birthdays': len(birthdays_this_month),
        'next_month_birthdays': len(birthdays_next_month),
        'birthdays_today': birthdays_today,
        'birthdays_this_week': birthdays_this_week,
        'birthdays_this_month': birthdays_this_month,
        'birthdays_next_month': birthdays_next_month,
        'selected_month': selected_month,
        'months': [{'value': i, 'label': f'Tháng {i}'} for i in range(1, 13)],
        'departments': Department.objects.all(),
        'monthly_birthday_data': json.dumps(monthly_birthday_data),
    }
    
    return render(request, 'hr/reports/birthday_report.html', context)


@login_required
def birthday_reminder_settings(request):
    """Cài đặt nhắc nhở sinh nhật"""
    if request.method == 'POST':
        # Lưu cài đặt vào session
        request.session['birthday_email_reminder'] = request.POST.get('email_reminder') == 'on'
        request.session['birthday_dashboard_notification'] = request.POST.get('dashboard_notification') == 'on'
        request.session['birthday_reminder_days'] = request.POST.get('reminder_days', '1')
        
        messages.success(request, 'Đã lưu cài đặt nhắc nhở sinh nhật')
        return redirect('hr:birthday_report')
    
    return redirect('hr:birthday_report')

