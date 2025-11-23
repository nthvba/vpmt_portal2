from celery import shared_task
from django.core.mail import send_mass_mail
from django.utils import timezone
from django.contrib.auth import get_user_model
from datetime import timedelta
import logging

from .models import WorkTask, WorkProgram
from core.models import Employee

logger = logging.getLogger(__name__)
User = get_user_model()


@shared_task
def check_overdue_tasks():
    """Check and notify about overdue tasks"""
    logger.info("Checking overdue tasks...")
    
    today = timezone.now().date()
    overdue_tasks = WorkTask.objects.filter(
        deadline__lt=today
    ).select_related('assignee', 'work_program')
    
    # Group tasks by assignee
    tasks_by_user = {}
    for task in overdue_tasks:
        if task.assignee:
            if task.assignee not in tasks_by_user:
                tasks_by_user[task.assignee] = []
            tasks_by_user[task.assignee].append(task)
    
    # Send emails
    messages = []
    for user, tasks in tasks_by_user.items():
        if user.email:
            subject = f'Thông báo: Bạn có {len(tasks)} công việc quá hạn'
            message = f'Kính gửi {user.get_full_name()},\n\n'
            message += f'Bạn có {len(tasks)} công việc đã quá hạn:\n\n'
            
            for task in tasks:
                message += f'- {task.content[:50]}... (Hạn: {task.deadline.strftime("%d/%m/%Y")})\n'
            
            message += '\nVui lòng hoàn thành các công việc này sớm nhất có thể.\n\n'
            message += 'Trân trọng,\nHệ thống Quản lý Đảng'
            
            messages.append((subject, message, 'noreply@example.com', [user.email]))
    
    if messages:
        send_mass_mail(messages, fail_silently=False)
        logger.info(f"Sent {len(messages)} overdue task notifications")
    
    return f"Checked {overdue_tasks.count()} overdue tasks"


@shared_task
def send_weekly_report():
    """Send weekly report to managers"""
    logger.info("Generating weekly report...")
    
    # Get managers (users with specific permissions)
    managers = User.objects.filter(
        is_staff=True,
        is_active=True
    ).exclude(email='')
    
    # Calculate statistics
    today = timezone.now().date()
    week_ago = today - timedelta(days=7)
    
    programs_created = WorkProgram.objects.filter(
        created_at__gte=week_ago
    ).count()
    
    tasks_created = WorkTask.objects.filter(
        created_at__gte=week_ago
    ).count()
    
    tasks_completed = WorkTask.objects.filter(
        results__completion_status='completed',
        results__created_at__gte=week_ago
    ).distinct().count()
    
    # Send emails
    messages = []
    for manager in managers:
        subject = 'Báo cáo tuần - Hệ thống Quản lý Chương trình Công tác'
        message = f'Kính gửi {manager.get_full_name()},\n\n'
        message += 'Báo cáo hoạt động tuần qua:\n\n'
        message += f'- Số chương trình mới: {programs_created}\n'
        message += f'- Số công việc mới: {tasks_created}\n'
        message += f'- Số công việc hoàn thành: {tasks_completed}\n\n'
        message += 'Trân trọng,\nHệ thống Quản lý Đảng'
        
        messages.append((subject, message, 'noreply@example.com', [manager.email]))
    
    if messages:
        send_mass_mail(messages, fail_silently=False)
        logger.info(f"Sent weekly report to {len(messages)} managers")
    
    return f"Sent weekly report to {len(messages)} managers"


@shared_task
def cleanup_old_files():
    """Clean up old temporary files"""
    logger.info("Cleaning up old files...")
    
    # Add cleanup logic here
    # For example: delete files older than 30 days
    
    return "Cleanup completed"


@shared_task
def export_report_async(report_type, filters, user_id):
    """Export report asynchronously"""
    logger.info(f"Exporting {report_type} report for user {user_id}...")
    
    # Add export logic here
    # Generate report and save to file
    # Send notification to user when complete
    
    return f"Report {report_type} exported successfully"
