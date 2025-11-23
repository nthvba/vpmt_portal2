from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator
from apps.hr.models import Department, Employee


class WorkCategory(models.Model):
    """Danh mục công việc"""
    LEVEL_CHOICES = [
        (1, 'Cấp 1'),
        (2, 'Cấp 2'),
        (3, 'Cấp 3'),
    ]
    
    code = models.CharField('Mã công việc', max_length=50, unique=True)
    name = models.CharField('Tên công việc', max_length=255)
    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='children',
        verbose_name='Công việc cha'
    )
    level = models.IntegerField('Cấp độ', choices=LEVEL_CHOICES, default=1)
    description = models.TextField('Mô tả', blank=True)
    order = models.IntegerField('Thứ tự', default=0)
    is_active = models.BooleanField('Hoạt động', default=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='work_categories_created',
        verbose_name='Người tạo'
    )
    created_at = models.DateTimeField('Ngày tạo', auto_now_add=True)
    updated_at = models.DateTimeField('Ngày cập nhật', auto_now=True)
    
    class Meta:
        db_table = 'wp_work_category'
        verbose_name = 'Danh mục công việc'
        verbose_name_plural = 'Danh mục công việc'
        ordering = ['level', 'order', 'code']
        indexes = [
            models.Index(fields=['code']),
            models.Index(fields=['level']),
            models.Index(fields=['parent']),
        ]
    
    def __str__(self):
        return f"{self.code} - {self.name}"
    
    def get_full_path(self):
        """Lấy đường dẫn đầy đủ của danh mục"""
        path = [self.name]
        parent = self.parent
        while parent:
            path.insert(0, parent.name)
            parent = parent.parent
        return ' > '.join(path)
    
    def get_children_count(self):
        """Đếm số danh mục con"""
        return self.children.filter(is_active=True).count()
    
    def save(self, *args, **kwargs):
        # Tự động xác định level dựa trên parent
        if self.parent:
            self.level = self.parent.level + 1
        else:
            self.level = 1
        super().save(*args, **kwargs)


class WorkProgram(models.Model):
    """Chương trình công tác"""
    PERIOD_CHOICES = [
        ('month', 'Tháng'),
        ('quarter', 'Quý'),
        ('year', 'Năm'),
    ]
    
    STATUS_CHOICES = [
        ('draft', 'Nháp'),
        ('pending', 'Chờ phê duyệt'),
        ('approved', 'Đã phê duyệt'),
        ('rejected', 'Từ chối'),
    ]
    
    code = models.CharField('Mã chương trình', max_length=50, unique=True)
    name = models.CharField('Tên chương trình', max_length=255)
    department = models.ForeignKey(
        Department,
        on_delete=models.CASCADE,
        related_name='work_programs',
        verbose_name='Phòng ban'
    )
    period_type = models.CharField('Loại kỳ', max_length=20, choices=PERIOD_CHOICES)
    year = models.IntegerField('Năm', validators=[MinValueValidator(2000)])
    month = models.IntegerField(
        'Tháng',
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(12)]
    )
    quarter = models.IntegerField(
        'Quý',
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(4)]
    )
    description = models.TextField('Mô tả', blank=True)
    status = models.CharField('Trạng thái', max_length=20, choices=STATUS_CHOICES, default='draft')
    
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='work_programs_created',
        verbose_name='Người tạo'
    )
    approved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='work_programs_approved',
        verbose_name='Người phê duyệt'
    )
    approved_at = models.DateTimeField('Ngày phê duyệt', null=True, blank=True)
    approval_note = models.TextField('Ghi chú phê duyệt', blank=True)
    
    created_at = models.DateTimeField('Ngày tạo', auto_now_add=True)
    updated_at = models.DateTimeField('Ngày cập nhật', auto_now=True)
    
    class Meta:
        db_table = 'wp_work_program'
        verbose_name = 'Chương trình công tác'
        verbose_name_plural = 'Chương trình công tác'
        ordering = ['-year', '-month', '-quarter']
        unique_together = [
            ['department', 'period_type', 'year', 'month'],
            ['department', 'period_type', 'year', 'quarter'],
        ]
        indexes = [
            models.Index(fields=['department', 'year']),
            models.Index(fields=['status']),
        ]
    
    def __str__(self):
        period = ''
        if self.period_type == 'month':
            period = f"Tháng {self.month}/{self.year}"
        elif self.period_type == 'quarter':
            period = f"Quý {self.quarter}/{self.year}"
        else:
            period = f"Năm {self.year}"
        return f"{self.department.name} - {period}"
    
    def get_total_tasks(self):
        """Tổng số công việc"""
        return self.tasks.count()
    
    def get_completed_tasks(self):
        """Số công việc đã hoàn thành"""
        return self.tasks.filter(
            results__completion_status__in=['completed_on_time', 'completed_late']
        ).distinct().count()
    
    def get_completion_rate(self):
        """Tỷ lệ hoàn thành"""
        total = self.get_total_tasks()
        if total == 0:
            return 0
        return round((self.get_completed_tasks() / total) * 100, 2)


class WorkTask(models.Model):
    """Công việc trong chương trình"""
    work_program = models.ForeignKey(
        WorkProgram,
        on_delete=models.CASCADE,
        related_name='tasks',
        verbose_name='Chương trình công tác'
    )
    work_category = models.ForeignKey(
        WorkCategory,
        on_delete=models.CASCADE,
        related_name='tasks',
        verbose_name='Danh mục công việc'
    )
    content = models.TextField('Nội dung công việc')
    director = models.ForeignKey(
        Employee,
        on_delete=models.SET_NULL,
        null=True,
        related_name='directed_tasks',
        verbose_name='Người chỉ đạo'
    )
    assignee = models.ForeignKey(
        Employee,
        on_delete=models.SET_NULL,
        null=True,
        related_name='assigned_tasks',
        verbose_name='Người thực hiện'
    )
    deadline = models.DateField('Thời gian hoàn thành')
    order = models.IntegerField('Thứ tự', default=0)
    notes = models.TextField('Ghi chú', blank=True)
    
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='work_tasks_created',
        verbose_name='Người tạo'
    )
    created_at = models.DateTimeField('Ngày tạo', auto_now_add=True)
    updated_at = models.DateTimeField('Ngày cập nhật', auto_now=True)
    
    class Meta:
        db_table = 'wp_work_task'
        verbose_name = 'Công việc'
        verbose_name_plural = 'Công việc'
        ordering = ['work_program', 'order', 'deadline']
        indexes = [
            models.Index(fields=['work_program', 'deadline']),
            models.Index(fields=['assignee']),
        ]
    
    def __str__(self):
        return f"{self.work_category.name} - {self.content[:50]}"
    
    def is_overdue(self):
        """Kiểm tra quá hạn"""
        if self.deadline < timezone.now().date():
            # Kiểm tra xem đã hoàn thành chưa
            completed = self.results.filter(
                completion_status__in=['completed_on_time', 'completed_late']
            ).exists()
            return not completed
        return False
    
    def get_latest_result(self):
        """Lấy kết quả thực hiện mới nhất"""
        return self.results.order_by('-created_at').first()


class TaskResult(models.Model):
    """Kết quả thực hiện công việc"""
    COMPLETION_STATUS_CHOICES = [
        ('completed_on_time', 'Hoàn thành - Đúng hạn'),
        ('completed_late', 'Hoàn thành - Quá hạn'),
        ('in_progress', 'Đang thực hiện'),
        ('not_completed', 'Chưa hoàn thành'),
    ]
    
    work_task = models.ForeignKey(
        WorkTask,
        on_delete=models.CASCADE,
        related_name='results',
        verbose_name='Công việc'
    )
    content = models.TextField('Nội dung đã thực hiện')
    completion_status = models.CharField(
        'Mức độ hoàn thành',
        max_length=30,
        choices=COMPLETION_STATUS_CHOICES
    )
    completion_date = models.DateField('Ngày hoàn thành', null=True, blank=True)
    executor = models.ForeignKey(
        Employee,
        on_delete=models.SET_NULL,
        null=True,
        related_name='task_results_executed',
        verbose_name='Người thực hiện'
    )
    coordinators = models.ManyToManyField(
        Employee,
        blank=True,
        related_name='task_results_coordinated',
        verbose_name='Người phối hợp'
    )
    attachments = models.FileField(
        'Tài liệu đính kèm',
        upload_to='wp/task_results/%Y/%m/',
        null=True,
        blank=True
    )
    notes = models.TextField('Ghi chú', blank=True)
    
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='task_results_created',
        verbose_name='Người tạo'
    )
    created_at = models.DateTimeField('Ngày tạo', auto_now_add=True)
    updated_at = models.DateTimeField('Ngày cập nhật', auto_now=True)
    
    class Meta:
        db_table = 'wp_task_result'
        verbose_name = 'Kết quả thực hiện'
        verbose_name_plural = 'Kết quả thực hiện'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['work_task', '-created_at']),
            models.Index(fields=['completion_status']),
        ]
    
    def __str__(self):
        return f"{self.work_task} - {self.get_completion_status_display()}"


class ExtraProgramTask(models.Model):
    """Công việc ngoài chương trình"""
    department = models.ForeignKey(
        Department,
        on_delete=models.CASCADE,
        related_name='extra_tasks',
        verbose_name='Phòng ban'
    )
    work_category = models.ForeignKey(
        WorkCategory,
        on_delete=models.CASCADE,
        related_name='extra_tasks',
        verbose_name='Danh mục công việc'
    )
    year = models.IntegerField('Năm', validators=[MinValueValidator(2000)])
    month = models.IntegerField(
        'Tháng',
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(12)]
    )
    quarter = models.IntegerField(
        'Quý',
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(4)]
    )
    content = models.TextField('Nội dung công việc')
    director = models.ForeignKey(
        Employee,
        on_delete=models.SET_NULL,
        null=True,
        related_name='directed_extra_tasks',
        verbose_name='Người chỉ đạo'
    )
    assignee = models.ForeignKey(
        Employee,
        on_delete=models.SET_NULL,
        null=True,
        related_name='assigned_extra_tasks',
        verbose_name='Người thực hiện'
    )
    completion_date = models.DateField('Ngày hoàn thành', null=True, blank=True)
    notes = models.TextField('Ghi chú', blank=True)
    
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='extra_tasks_created',
        verbose_name='Người tạo'
    )
    created_at = models.DateTimeField('Ngày tạo', auto_now_add=True)
    updated_at = models.DateTimeField('Ngày cập nhật', auto_now=True)
    
    class Meta:
        db_table = 'wp_extra_program_task'
        verbose_name = 'Công việc ngoài chương trình'
        verbose_name_plural = 'Công việc ngoài chương trình'
        ordering = ['-year', '-month', '-quarter', '-created_at']
        indexes = [
            models.Index(fields=['department', 'year']),
        ]
    
    def __str__(self):
        return f"{self.department.name} - {self.content[:50]}"


class ExtraTaskResult(models.Model):
    """Kết quả công việc ngoài chương trình"""
    COMPLETION_STATUS_CHOICES = [
        ('completed_on_time', 'Hoàn thành - Đúng hạn'),
        ('completed_late', 'Hoàn thành - Quá hạn'),
        ('in_progress', 'Đang thực hiện'),
        ('not_completed', 'Chưa hoàn thành'),
    ]
    
    extra_task = models.ForeignKey(
        ExtraProgramTask,
        on_delete=models.CASCADE,
        related_name='results',
        verbose_name='Công việc ngoài chương trình'
    )
    content = models.TextField('Nội dung đã thực hiện')
    completion_status = models.CharField(
        'Mức độ hoàn thành',
        max_length=30,
        choices=COMPLETION_STATUS_CHOICES
    )
    completion_date = models.DateField('Ngày hoàn thành', null=True, blank=True)
    executor = models.ForeignKey(
        Employee,
        on_delete=models.SET_NULL,
        null=True,
        related_name='extra_results_executed',
        verbose_name='Người thực hiện'
    )
    coordinators = models.ManyToManyField(
        Employee,
        blank=True,
        related_name='extra_results_coordinated',
        verbose_name='Người phối hợp'
    )
    attachments = models.FileField(
        'Tài liệu đính kèm',
        upload_to='wp/extra_results/%Y/%m/',
        null=True,
        blank=True
    )
    notes = models.TextField('Ghi chú', blank=True)
    
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='extra_results_created',
        verbose_name='Người tạo'
    )
    created_at = models.DateTimeField('Ngày tạo', auto_now_add=True)
    updated_at = models.DateTimeField('Ngày cập nhật', auto_now=True)
    
    class Meta:
        db_table = 'wp_extra_task_result'
        verbose_name = 'Kết quả ngoài chương trình'
        verbose_name_plural = 'Kết quả ngoài chương trình'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['extra_task', '-created_at']),
        ]
    
    def __str__(self):
        return f"{self.extra_task} - {self.get_completion_status_display()}"
