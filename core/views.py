"""
Views for core app
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.auth.models import User, Group, Permission
from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import render
from django.contrib import messages
from django.db.models import Q, Count
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from .forms import LoginForm, UserCreateForm, UserUpdateForm, GroupForm
from .models import UserProfile, AuditLog
import random
import logging

logger = logging.getLogger(__name__)


def login_view(request):
    """Login view with support for both Django and LDAP authentication"""
    if request.user.is_authenticated:
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']
            auth_type = form.cleaned_data['auth_type']
            input_code = form.cleaned_data.get('verify_code', '')
            session_code = request.session.get('login_verify_code', '')
            if input_code != session_code:
                form.add_error('verify_code', 'Mã xác nhận không đúng.')
                code = f"{random.randint(0, 99999):05d}"
                request.session['login_verify_code'] = code
                return render(request, 'login.html', {'form': form, 'verify_code': code})
            
            # Authenticate user
            user = authenticate(
                request,
                username=username,
                password=password,
                auth_type=auth_type
            )
            
            if user is not None:
                login(request, user)
                
                # Log the login
                AuditLog.objects.create(
                    user=user,
                    action='LOGIN',
                    model_name='User',
                    object_id=str(user.id),
                    description=f'User logged in via {auth_type}',
                    ip_address=get_client_ip(request),
                    user_agent=request.META.get('HTTP_USER_AGENT', '')
                )
                
                messages.success(request, f'Chào mừng, {user.get_full_name() or user.username}!')
                next_url = request.GET.get('next', 'dashboard')
                return redirect(next_url)
            else:
                messages.error(request, 'Tên đăng nhập hoặc mật khẩu không đúng.')
                logger.warning(f'Failed login attempt for username: {username} via {auth_type}')
    else:
        form = LoginForm()
        code = f"{random.randint(0, 99999):05d}"
        request.session['login_verify_code'] = code
        return render(request, 'login.html', {'form': form, 'verify_code': code})
    code = f"{random.randint(0, 99999):05d}"
    request.session['login_verify_code'] = code
    return render(request, 'login.html', {'form': form, 'verify_code': code})


@login_required
def logout_view(request):
    """Logout view"""
    # Log the logout
    AuditLog.objects.create(
        user=request.user,
        action='LOGOUT',
        model_name='User',
        object_id=str(request.user.id),
        description='User logged out',
        ip_address=get_client_ip(request),
        user_agent=request.META.get('HTTP_USER_AGENT', '')
    )
    
    logout(request)
    messages.info(request, 'Bạn đã đăng xuất thành công.')
    return redirect('login')


@login_required
def dashboard_view(request):
    """Dashboard view"""
    # Get statistics
    total_users = User.objects.count()
    active_users = User.objects.filter(is_active=True).count()
    total_groups = Group.objects.count()
    total_permissions = Permission.objects.count()
    
    # Recent users
    recent_users = User.objects.order_by('-date_joined')[:5]
    
    # Recent audit logs
    recent_logs = AuditLog.objects.select_related('user').order_by('-timestamp')[:10]
    
    context = {
        'total_users': total_users,
        'active_users': active_users,
        'total_groups': total_groups,
        'total_permissions': total_permissions,
        'recent_users': recent_users,
        'recent_logs': recent_logs,
    }
    
    return render(request, 'dashboard.html', context)


@login_required
@permission_required('auth.view_user', raise_exception=True)
def user_list_view(request):
    """List all users"""
    search_query = request.GET.get('search', '')
    filter_active = request.GET.get('active', '')
    filter_staff = request.GET.get('staff', '')
    
    users = User.objects.select_related('profile').prefetch_related('groups')
    
    # Apply filters
    if search_query:
        users = users.filter(
            Q(username__icontains=search_query) |
            Q(email__icontains=search_query) |
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query)
        )
    
    if filter_active:
        users = users.filter(is_active=filter_active == 'true')
    
    if filter_staff:
        users = users.filter(is_staff=filter_staff == 'true')
    
    # Pagination
    paginator = Paginator(users, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'search_query': search_query,
        'filter_active': filter_active,
        'filter_staff': filter_staff,
    }
    
    return render(request, 'users/list.html', context)


@login_required
@permission_required('auth.view_user', raise_exception=True)
def user_detail_view(request, pk):
    """View user details"""
    user = get_object_or_404(User.objects.select_related('profile').prefetch_related('groups'), pk=pk)
    
    # Get user's audit logs
    audit_logs = AuditLog.objects.filter(user=user).order_by('-timestamp')[:20]
    
    context = {
        'user_obj': user,
        'audit_logs': audit_logs,
    }
    
    return render(request, 'users/detail.html', context)


@login_required
@permission_required('auth.add_user', raise_exception=True)
def user_create_view(request):
    """Create new user"""
    if request.method == 'POST':
        form = UserCreateForm(request.POST)
        if form.is_valid():
            user = form.save()
            
            # Log the action
            AuditLog.objects.create(
                user=request.user,
                action='CREATE',
                model_name='User',
                object_id=str(user.id),
                description=f'Created user: {user.username}',
                ip_address=get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', '')
            )
            
            messages.success(request, f'Người dùng {user.username} đã được tạo thành công.')
            return redirect('user_detail', pk=user.pk)
    else:
        form = UserCreateForm()
    
    context = {'form': form, 'action': 'create'}
    return render(request, 'users/form.html', context)


@login_required
@permission_required('auth.change_user', raise_exception=True)
def user_update_view(request, pk):
    """Update user"""
    user = get_object_or_404(User, pk=pk)
    
    if request.method == 'POST':
        form = UserUpdateForm(request.POST, request.FILES, instance=user)
        if form.is_valid():
            user = form.save()
            
            # Log the action
            AuditLog.objects.create(
                user=request.user,
                action='UPDATE',
                model_name='User',
                object_id=str(user.id),
                description=f'Updated user: {user.username}',
                ip_address=get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', '')
            )
            
            messages.success(request, f'Người dùng {user.username} đã được cập nhật.')
            return redirect('user_detail', pk=user.pk)
    else:
        form = UserUpdateForm(instance=user)
    
    context = {'form': form, 'user_obj': user, 'action': 'update'}
    return render(request, 'users/form.html', context)


@login_required
@permission_required('auth.delete_user', raise_exception=True)
def user_delete_view(request, pk):
    """Delete user"""
    user = get_object_or_404(User, pk=pk)
    
    if request.method == 'POST':
        username = user.username
        user_id = user.id
        
        # Log the action before deleting
        AuditLog.objects.create(
            user=request.user,
            action='DELETE',
            model_name='User',
            object_id=str(user_id),
            description=f'Deleted user: {username}',
            ip_address=get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', '')
        )
        
        user.delete()
        messages.success(request, f'Người dùng {username} đã được xóa.')
        return redirect('user_list')
    
    context = {'user_obj': user}
    return render(request, 'users/delete.html', context)


@login_required
@permission_required('auth.view_group', raise_exception=True)
def group_list_view(request):
    """List all groups"""
    search_query = request.GET.get('search', '')
    
    groups = Group.objects.annotate(user_count=Count('user')).prefetch_related('permissions')
    
    if search_query:
        groups = groups.filter(name__icontains=search_query)
    
    # Pagination
    paginator = Paginator(groups, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'search_query': search_query,
    }
    
    return render(request, 'groups/list.html', context)


@login_required
@permission_required('auth.view_group', raise_exception=True)
def group_detail_view(request, pk):
    """View group details"""
    group = get_object_or_404(Group.objects.prefetch_related('permissions', 'user_set'), pk=pk)
    
    context = {'group': group}
    return render(request, 'groups/detail.html', context)


@login_required
@permission_required('auth.add_group', raise_exception=True)
def group_create_view(request):
    """Create new group"""
    if request.method == 'POST':
        form = GroupForm(request.POST)
        if form.is_valid():
            group = form.save()
            
            # Log the action
            AuditLog.objects.create(
                user=request.user,
                action='CREATE',
                model_name='Group',
                object_id=str(group.id),
                description=f'Created group: {group.name}',
                ip_address=get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', '')
            )
            
            messages.success(request, f'Nhóm {group.name} đã được tạo thành công.')
            return redirect('group_detail', pk=group.pk)
    else:
        form = GroupForm()
    
    context = {'form': form, 'action': 'create'}
    return render(request, 'groups/form.html', context)


@login_required
@permission_required('auth.change_group', raise_exception=True)
def group_update_view(request, pk):
    """Update group"""
    group = get_object_or_404(Group, pk=pk)
    
    if request.method == 'POST':
        form = GroupForm(request.POST, instance=group)
        if form.is_valid():
            group = form.save()
            
            # Log the action
            AuditLog.objects.create(
                user=request.user,
                action='UPDATE',
                model_name='Group',
                object_id=str(group.id),
                description=f'Updated group: {group.name}',
                ip_address=get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', '')
            )
            
            messages.success(request, f'Nhóm {group.name} đã được cập nhật.')
            return redirect('group_detail', pk=group.pk)
    else:
        form = GroupForm(instance=group)
    
    context = {'form': form, 'group': group, 'action': 'update'}
    return render(request, 'groups/form.html', context)


@login_required
@permission_required('auth.delete_group', raise_exception=True)
def group_delete_view(request, pk):
    """Delete group"""
    group = get_object_or_404(Group, pk=pk)
    
    if request.method == 'POST':
        group_name = group.name
        group_id = group.id
        
        # Log the action before deleting
        AuditLog.objects.create(
            user=request.user,
            action='DELETE',
            model_name='Group',
            object_id=str(group_id),
            description=f'Deleted group: {group_name}',
            ip_address=get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', '')
        )
        
        group.delete()
        messages.success(request, f'Nhóm {group_name} đã được xóa.')
        return redirect('group_list')
    
    context = {'group': group}
    return render(request, 'groups/delete.html', context)


@login_required
@permission_required('auth.view_permission', raise_exception=True)
def permission_list_view(request):
    """List all permissions"""
    search_query = request.GET.get('search', '')
    app_filter = request.GET.get('app', '')
    
    permissions = Permission.objects.select_related('content_type')
    
    if search_query:
        permissions = permissions.filter(
            Q(name__icontains=search_query) |
            Q(codename__icontains=search_query)
        )
    
    if app_filter:
        permissions = permissions.filter(content_type__app_label=app_filter)
    
    # Get unique apps
    apps = Permission.objects.values_list(
        'content_type__app_label', flat=True
    ).distinct().order_by('content_type__app_label')
    
    # Pagination
    paginator = Paginator(permissions, 50)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'search_query': search_query,
        'app_filter': app_filter,
        'apps': apps,
    }
    
    return render(request, 'permissions/list.html', context)


def get_client_ip(request):
    """Get client IP address from request"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip

@login_required
@staff_member_required
def audit_log_view(request):
    """View to display audit logs"""
    logs = AuditLog.objects.select_related('user', 'content_type').all()
    
    # Filters
    user = request.GET.get('user')
    action = request.GET.get('action')
    model_name = request.GET.get('model_name')
    from_date = request.GET.get('from_date')
    to_date = request.GET.get('to_date')
    
    if user:
        logs = logs.filter(user__username__icontains=user)
    
    if action:
        logs = logs.filter(action=action)
    
    if model_name:
        logs = logs.filter(model_name__icontains=model_name)
    
    if from_date:
        logs = logs.filter(timestamp__gte=from_date)
    
    if to_date:
        logs = logs.filter(timestamp__lte=to_date)
    
    # Pagination
    paginator = Paginator(logs, 50)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
    }
    
    return render(request, 'core/audit_log.html', context)
