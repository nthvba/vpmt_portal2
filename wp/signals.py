from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.utils import timezone
from .models import WorkProgram, WorkTask, TaskResult, ExtraProgramTask


@receiver(pre_save, sender=WorkProgram)
def generate_program_code(sender, instance, **kwargs):
    """Tự động tạo mã chương trình nếu chưa có"""
    if not instance.code:
        # Format: CT-DEPT-YEAR-XXX
        dept_code = instance.department.code if hasattr(instance.department, 'code') else 'DEPT'
        year = instance.year
        
        # Đếm số chương trình trong năm
        count = WorkProgram.objects.filter(
            department=instance.department,
            year=year
        ).count() + 1
        
        instance.code = f"CT-{dept_code}-{year}-{count:03d}"


@receiver(post_save, sender=WorkProgram)
def handle_program_approval(sender, instance, created, **kwargs):
    """Xử lý khi chương trình được phê duyệt"""
    if not created and instance.status == 'approved' and not instance.approved_at:
        instance.approved_at = timezone.now()
        instance.save(update_fields=['approved_at'])


@receiver(post_save, sender=TaskResult)
def update_task_completion(sender, instance, created, **kwargs):
    """Cập nhật trạng thái hoàn thành của công việc"""
    if instance.completion_status == 'completed':
        task = instance.work_task
        # Có thể thêm logic cập nhật trạng thái task ở đây
        pass


@receiver(pre_save, sender=WorkTask)
def validate_task_deadline(sender, instance, **kwargs):
    """Kiểm tra deadline của task"""
    if instance.deadline and instance.deadline < timezone.now().date():
        # Log hoặc thông báo về task quá hạn
        pass
