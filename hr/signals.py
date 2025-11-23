from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.contrib.auth.models import User
from core.models import AuditLog
from .models import Department, Position, Employee, LeaveRequest


@receiver(post_save, sender=Department)
def log_department_save(sender, instance, created, **kwargs):
    action = 'create' if created else 'update'
    AuditLog.objects.create(
        user=instance.created_by,
        action=action,
        model_name='Department',
        object_id=instance.id,
        object_repr=str(instance),
        changes=f"{'Tạo mới' if created else 'Cập nhật'} phòng ban: {instance.name}"
    )


@receiver(post_delete, sender=Department)
def log_department_delete(sender, instance, **kwargs):
    AuditLog.objects.create(
        user=None,
        action='delete',
        model_name='Department',
        object_id=instance.id,
        object_repr=str(instance),
        changes=f"Xóa phòng ban: {instance.name}"
    )


@receiver(post_save, sender=Position)
def log_position_save(sender, instance, created, **kwargs):
    action = 'create' if created else 'update'
    AuditLog.objects.create(
        user=instance.created_by,
        action=action,
        model_name='Position',
        object_id=instance.id,
        object_repr=str(instance),
        changes=f"{'Tạo mới' if created else 'Cập nhật'} chức vụ: {instance.name}"
    )


@receiver(post_delete, sender=Position)
def log_position_delete(sender, instance, **kwargs):
    AuditLog.objects.create(
        user=None,
        action='delete',
        model_name='Position',
        object_id=instance.id,
        object_repr=str(instance),
        changes=f"Xóa chức vụ: {instance.name}"
    )


@receiver(post_save, sender=Employee)
def log_employee_save(sender, instance, created, **kwargs):
    action = 'create' if created else 'update'
    AuditLog.objects.create(
        user=instance.created_by,
        action=action,
        model_name='Employee',
        object_id=instance.id,
        object_repr=str(instance),
        changes=f"{'Tạo mới' if created else 'Cập nhật'} nhân viên: {instance.full_name}"
    )


@receiver(post_delete, sender=Employee)
def log_employee_delete(sender, instance, **kwargs):
    AuditLog.objects.create(
        user=None,
        action='delete',
        model_name='Employee',
        object_id=instance.id,
        object_repr=str(instance),
        changes=f"Xóa nhân viên: {instance.full_name}"
    )


@receiver(post_save, sender=LeaveRequest)
def log_leave_request_save(sender, instance, created, **kwargs):
    action = 'create' if created else 'update'
    AuditLog.objects.create(
        user=instance.created_by,
        action=action,
        model_name='LeaveRequest',
        object_id=instance.id,
        object_repr=str(instance),
        changes=f"{'Tạo mới' if created else 'Cập nhật'} đơn nghỉ phép: {instance.employee.full_name}"
    )


@receiver(post_delete, sender=LeaveRequest)
def log_leave_request_delete(sender, instance, **kwargs):
    AuditLog.objects.create(
        user=None,
        action='delete',
        model_name='LeaveRequest',
        object_id=instance.id,
        object_repr=str(instance),
        changes=f"Xóa đơn nghỉ phép: {instance.employee.full_name}"
    )
