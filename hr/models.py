from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from datetime import date, timedelta


class Department(models.Model):
    """Phòng ban"""
    code = models.CharField('Mã phòng ban', max_length=20, unique=True)
    name = models.CharField('Tên phòng ban', max_length=200)
    description = models.TextField('Mô tả', blank=True)
    parent = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='children',
        verbose_name='Phòng ban cha'
    )
    manager = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='managed_departments',
        verbose_name='Trưởng phòng'
    )
    phone = models.CharField('Điện thoại', max_length=20, blank=True)
    email = models.EmailField('Email', blank=True)
    address = models.TextField('Địa chỉ', blank=True)
    is_active = models.BooleanField('Hoạt động', default=True)
    created_at = models.DateTimeField('Ngày tạo', auto_now_add=True)
    updated_at = models.DateTimeField('Ngày cập nhật', auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_departments',
        verbose_name='Người tạo'
    )

    class Meta:
        db_table = 'hr_departments'
        verbose_name = 'Phòng ban'
        verbose_name_plural = 'Phòng ban'
        ordering = ['code']

    def __str__(self):
        return f"{self.code} - {self.name}"

    def get_all_employees(self):
        """Lấy tất cả nhân viên trong phòng ban và các phòng ban con"""
        departments = [self]
        departments.extend(self.get_all_children())
        return Employee.objects.filter(department__in=departments)

    def get_all_children(self):
        """Lấy tất cả phòng ban con"""
        children = list(self.children.all())
        for child in list(children):
            children.extend(child.get_all_children())
        return children

    def get_employee_count(self):
        """Đếm số nhân viên"""
        return self.employees.filter(is_active=True).count()


class Position(models.Model):
    """Chức vụ"""
    code = models.CharField('Mã chức vụ', max_length=20, unique=True)
    name = models.CharField('Tên chức vụ', max_length=200)
    description = models.TextField('Mô tả', blank=True)
    level = models.IntegerField(
        'Cấp bậc',
        default=1,
        validators=[MinValueValidator(1), MaxValueValidator(10)]
    )
    is_active = models.BooleanField('Hoạt động', default=True)
    created_at = models.DateTimeField('Ngày tạo', auto_now_add=True)
    updated_at = models.DateTimeField('Ngày cập nhật', auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_positions',
        verbose_name='Người tạo'
    )

    class Meta:
        db_table = 'hr_positions'
        verbose_name = 'Chức vụ'
        verbose_name_plural = 'Chức vụ'
        ordering = ['level', 'code']

    def __str__(self):
        return f"{self.code} - {self.name}"

    def get_employee_count(self):
        """Đếm số nhân viên"""
        return self.employees.filter(is_active=True).count()


class Employee(models.Model):
    """Nhân viên"""
    GENDER_CHOICES = [
        ('M', 'Nam'),
        ('F', 'Nữ'),
        ('O', 'Khác'),
    ]

    MARITAL_STATUS_CHOICES = [
        ('single', 'Độc thân'),
        ('married', 'Đã kết hôn'),
        ('divorced', 'Đã ly hôn'),
        ('widowed', 'Góa'),
    ]

    # Thông tin cơ bản
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='employee',
        verbose_name='Tài khoản'
    )
    employee_code = models.CharField('Mã nhân viên', max_length=20, unique=True)
    
    # Thông tin cá nhân
    full_name = models.CharField('Họ và tên', max_length=200)
    gender = models.CharField('Giới tính', max_length=1, choices=GENDER_CHOICES, default='M')
    date_of_birth = models.DateField('Ngày sinh', null=True, blank=True)
    place_of_birth = models.CharField('Nơi sinh', max_length=200, blank=True)
    id_number = models.CharField('CMND/CCCD', max_length=20, blank=True)
    id_issue_date = models.DateField('Ngày cấp', null=True, blank=True)
    id_issue_place = models.CharField('Nơi cấp', max_length=200, blank=True)
    nationality = models.CharField('Quốc t적', max_length=100, default='Việt Nam')
    ethnicity = models.CharField('Dân tộc', max_length=100, default='Kinh')
    religion = models.CharField('Tôn giáo', max_length=100, blank=True)
    marital_status = models.CharField(
        'Tình trạng hôn nhân',
        max_length=20,
        choices=MARITAL_STATUS_CHOICES,
        default='single'
    )

    # Thông tin liên hệ
    phone = models.CharField('Điện thoại', max_length=20, blank=True)
    personal_email = models.EmailField('Email cá nhân', blank=True)
    permanent_address = models.TextField('Địa chỉ thường trú', blank=True)
    current_address = models.TextField('Địa chỉ hiện tại', blank=True)
    emergency_contact_name = models.CharField('Người liên hệ khẩn cấp', max_length=200, blank=True)
    emergency_contact_phone = models.CharField('SĐT người liên hệ khẩn cấp', max_length=20, blank=True)
    emergency_contact_relationship = models.CharField('Mối quan hệ', max_length=100, blank=True)

    # Thông tin công việc
    department = models.ForeignKey(
        Department,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='employees',
        verbose_name='Phòng ban'
    )
    position = models.ForeignKey(
        Position,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='employees',
        verbose_name='Chức vụ'
    )
    join_date = models.DateField('Ngày vào làm')
    probation_end_date = models.DateField('Ngày hết thử việc', null=True, blank=True)
    contract_type = models.CharField('Loại hợp đồng', max_length=100, blank=True)
    contract_start_date = models.DateField('Ngày bắt đầu HĐ', null=True, blank=True)
    contract_end_date = models.DateField('Ngày kết thúc HĐ', null=True, blank=True)
    
    # Thông tin lương
    basic_salary = models.DecimalField(
        'Lương cơ bản',
        max_digits=15,
        decimal_places=2,
        default=0
    )
    bank_account = models.CharField('Số tài khoản', max_length=50, blank=True)
    bank_name = models.CharField('Ngân hàng', max_length=200, blank=True)
    bank_branch = models.CharField('Chi nhánh', max_length=200, blank=True)
    
    # Thông tin khác
    education_level = models.CharField('Trình độ học vấn', max_length=100, blank=True)
    major = models.CharField('Chuyên ngành', max_length=200, blank=True)
    degree = models.CharField('Bằng cấp', max_length=200, blank=True)
    skills = models.TextField('Kỹ năng', blank=True)
    certifications = models.TextField('Chứng chỉ', blank=True)
    
    # Ảnh đại diện
    avatar = models.ImageField('Ảnh đại diện', upload_to='employees/avatars/', blank=True, null=True)
    
    # Trạng thái
    is_active = models.BooleanField('Đang làm việc', default=True)
    resignation_date = models.DateField('Ngày nghỉ việc', null=True, blank=True)
    resignation_reason = models.TextField('Lý do nghỉ việc', blank=True)
    
    # Ghi chú
    notes = models.TextField('Ghi chú', blank=True)
    
    # Metadata
    created_at = models.DateTimeField('Ngày tạo', auto_now_add=True)
    updated_at = models.DateTimeField('Ngày cập nhật', auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_employees',
        verbose_name='Người tạo'
    )

    class Meta:
        db_table = 'hr_employees'
        verbose_name = 'Nhân viên'
        verbose_name_plural = 'Nhân viên'
        ordering = ['employee_code']

    def __str__(self):
        return f"{self.employee_code} - {self.full_name}"

    def get_age(self):
        """Tính tuổi"""
        if self.date_of_birth:
            today = date.today()
            return today.year - self.date_of_birth.year - (
                (today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day)
            )
        return None

    def get_working_years(self):
        """Tính số năm làm việc"""
        if self.join_date:
            if self.is_active:
                end_date = date.today()
            else:
                end_date = self.resignation_date or date.today()
            
            years = end_date.year - self.join_date.year
            if (end_date.month, end_date.day) < (self.join_date.month, self.join_date.day):
                years -= 1
            return years
        return 0

    def get_annual_leave_days(self):
        """Tính số ngày phép năm"""
        working_years = self.get_working_years()
        base_days = 12
        additional_days = working_years // 5
        return base_days + additional_days

    """ def get_remaining_leave_days(self):
        ##Tính số ngày phép còn lại
        current_year = timezone.now().year
        total_days = self.get_annual_leave_days()
        used_days = self.leave_requests.filter(
            leave_type='annual',
            status='approved',
            start_date__year=current_year
        ).aggregate(
            total=models.Sum('total_days')
        )['total'] or 0
        return total_days - used_days """
def get_remaining_leave_days(self):
        """Lấy số ngày phép còn lại trong năm hiện tại"""
        from datetime import datetime
        current_year = datetime.now().year
        
        try:
            leave_balance = LeaveBalance.objects.get(
                employee=self,
                year=current_year
            )
            return leave_balance.remaining_days
        except LeaveBalance.DoesNotExist:
            # Nếu chưa có bản ghi, tạo mới với 12 ngày phép mặc định
            leave_balance = LeaveBalance.objects.create(
                employee=self,
                year=current_year,
                total_days=12,
                used_days=0,
                remaining_days=12,
                carried_over=0
            )
            return leave_balance.remaining_days
    
def get_used_leave_days(self, year=None):
        """Lấy số ngày phép đã sử dụng"""
        from datetime import datetime
        
        if year is None:
            year = datetime.now().year
        
        try:
            leave_balance = LeaveBalance.objects.get(
                employee=self,
                year=year
            )
            return leave_balance.used_days
        except LeaveBalance.DoesNotExist:
            return 0
    
def get_total_leave_days(self, year=None):
        """Lấy tổng số ngày phép trong năm"""
        from datetime import datetime
        
        if year is None:
            year = datetime.now().year
        
        try:
            leave_balance = LeaveBalance.objects.get(
                employee=self,
                year=year
            )
            return leave_balance.total_days
        except LeaveBalance.DoesNotExist:
            return 12  # Mặc định 12 ngày
    
def calculate_leave_days(self, start_date, end_date):
        """Tính số ngày nghỉ (không tính thứ 7, chủ nhật)"""
        from datetime import timedelta
        
        if not start_date or not end_date:
            return 0
        
        total_days = 0
        current_date = start_date
        
        while current_date <= end_date:
            # Chỉ tính các ngày từ thứ 2 đến thứ 6
            if current_date.weekday() < 5:  # 0-4 là thứ 2-6
                total_days += 1
            current_date += timedelta(days=1)
        
        return total_days
    
def update_leave_balance(self):
        """Cập nhật số dư phép dựa trên các đơn nghỉ đã duyệt"""
        from datetime import datetime
        
        current_year = datetime.now().year
        
        # Lấy hoặc tạo leave balance
        leave_balance, created = LeaveBalance.objects.get_or_create(
            employee=self,
            year=current_year,
            defaults={
                'total_days': 12,
                'used_days': 0,
                'remaining_days': 12,
                'carried_over': 0
            }
        )
        
        # Tính tổng số ngày đã nghỉ (chỉ tính đơn đã duyệt và là phép năm)
        approved_leaves = LeaveRequest.objects.filter(
            employee=self,
            status='approved',
            leave_type='annual',  # Chỉ tính phép năm
            start_date__year=current_year
        )
        
        total_used = 0
        for leave in approved_leaves:
            if leave.start_date and leave.end_date:
                # Tính số ngày (bao gồm cả ngày đầu và ngày cuối)
                days = self.calculate_leave_days(leave.start_date, leave.end_date)
                total_used += days
        
        # Cập nhật
        leave_balance.used_days = total_used
        leave_balance.save()  # save() sẽ tự động tính remaining_days
        
        return leave_balance



def is_birthday_this_week(self):
        """Kiểm tra sinh nhật trong tuần này"""
        if not self.date_of_birth:
            return False
        today = date.today()
        week_start = today - timedelta(days=today.weekday())
        week_end = week_start + timedelta(days=6)
        
        birthday_this_year = date(today.year, self.date_of_birth.month, self.date_of_birth.day)
        return week_start <= birthday_this_year <= week_end

def is_birthday_this_month(self):
        """Kiểm tra sinh nhật trong tháng này"""
        if not self.date_of_birth:
            return False
        today = date.today()
        return self.date_of_birth.month == today.month


class LeaveType(models.Model):
    """Loại nghỉ phép"""
    code = models.CharField('Mã loại', max_length=20, unique=True)
    name = models.CharField('Tên loại', max_length=200)
    description = models.TextField('Mô tả', blank=True)
    is_paid = models.BooleanField('Có lương', default=True)
    max_days_per_year = models.IntegerField('Số ngày tối đa/năm', null=True, blank=True)
    requires_approval = models.BooleanField('Cần phê duyệt', default=True)
    color = models.CharField('Màu sắc', max_length=7, default='#007bff')
    is_active = models.BooleanField('Hoạt động', default=True)
    created_at = models.DateTimeField('Ngày tạo', auto_now_add=True)
    updated_at = models.DateTimeField('Ngày cập nhật', auto_now=True)

    class Meta:
        db_table = 'hr_leave_types'
        verbose_name = 'Loại nghỉ phép'
        verbose_name_plural = 'Loại nghỉ phép'
        ordering = ['code']

    def __str__(self):
        return f"{self.code} - {self.name}"


class LeaveRequest(models.Model):
    """Đơn xin nghỉ phép"""
    STATUS_CHOICES = [
        ('pending', 'Chờ duyệt'),
        ('approved', 'Đã duyệt'),
        ('rejected', 'Từ chối'),
        ('cancelled', 'Đã hủy'),
    ]

    employee = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        related_name='leave_requests',
        verbose_name='Nhân viên'
    )
    leave_type = models.ForeignKey(
        LeaveType,
        on_delete=models.PROTECT,
        related_name='leave_requests',
        verbose_name='Loại nghỉ phép'
    )
    start_date = models.DateField('Ngày bắt đầu')
    end_date = models.DateField('Ngày kết thúc')
    total_days = models.DecimalField('Số ngày', max_digits=5, decimal_places=1)
    reason = models.TextField('Lý do')
    status = models.CharField(
        'Trạng thái',
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending'
    )
    
    # Thông tin phê duyệt
    approved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_leaves',
        verbose_name='Người phê duyệt'
    )
    approved_at = models.DateTimeField('Ngày phê duyệt', null=True, blank=True)
    approval_note = models.TextField('Ghi chú phê duyệt', blank=True)
    
    # File đính kèm
    attachment = models.FileField(
        'File đính kèm',
        upload_to='leaves/attachments/',
        blank=True,
        null=True
    )
    
    # Metadata
    created_at = models.DateTimeField('Ngày tạo', auto_now_add=True)
    updated_at = models.DateTimeField('Ngày cập nhật', auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_leave_requests',
        verbose_name='Người tạo'
    )

    class Meta:
        db_table = 'hr_leave_requests'
        verbose_name = 'Đơn xin nghỉ phép'
        verbose_name_plural = 'Đơn xin nghỉ phép'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.employee.full_name} - {self.leave_type.name} ({self.start_date} - {self.end_date})"

    def clean(self):
        from django.core.exceptions import ValidationError
        
        if self.start_date and self.end_date:
            if self.start_date > self.end_date:
                raise ValidationError('Ngày bắt đầu phải trước ngày kết thúc')
            
            # Kiểm tra trùng lặp
            overlapping = LeaveRequest.objects.filter(
                employee=self.employee,
                status__in=['pending', 'approved']
            ).exclude(pk=self.pk).filter(
                start_date__lte=self.end_date,
                end_date__gte=self.start_date
            )
            
            if overlapping.exists():
                raise ValidationError('Đã có đơn nghỉ phép trong khoảng thời gian này')

    def save(self, *args, **kwargs):
        # Tính số ngày nghỉ
        if self.start_date and self.end_date:
            delta = self.end_date - self.start_date
            self.total_days = delta.days + 1
        
        super().save(*args, **kwargs)

    def approve(self, user, note=''):
        """Phê duyệt đơn"""
        self.status = 'approved'
        self.approved_by = user
        self.approved_at = timezone.now()
        self.approval_note = note
        self.save()

    def reject(self, user, note=''):
        """Từ chối đơn"""
        self.status = 'rejected'
        self.approved_by = user
        self.approved_at = timezone.now()
        self.approval_note = note
        self.save()

    def cancel(self):
        """Hủy đơn"""
        if self.status == 'pending':
            self.status = 'cancelled'
            self.save()


class EmployeeDocument(models.Model):
    """Tài liệu nhân viên"""
    DOCUMENT_TYPE_CHOICES = [
        ('contract', 'Hợp đồng'),
        ('certificate', 'Chứng chỉ'),
        ('degree', 'Bằng cấp'),
        ('id', 'CMND/CCCD'),
        ('other', 'Khác'),
    ]

    employee = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        related_name='documents',
        verbose_name='Nhân viên'
    )
    document_type = models.CharField(
        'Loại tài liệu',
        max_length=20,
        choices=DOCUMENT_TYPE_CHOICES
    )
    title = models.CharField('Tiêu đề', max_length=200)
    description = models.TextField('Mô tả', blank=True)
    file = models.FileField('File', upload_to='employees/documents/')
    issue_date = models.DateField('Ngày cấp', null=True, blank=True)
    expiry_date = models.DateField('Ngày hết hạn', null=True, blank=True)
    created_at = models.DateTimeField('Ngày tạo', auto_now_add=True)
    updated_at = models.DateTimeField('Ngày cập nhật', auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_documents',
        verbose_name='Người tạo'
    )

    class Meta:
        db_table = 'hr_employee_documents'
        verbose_name = 'Tài liệu nhân viên'
        verbose_name_plural = 'Tài liệu nhân viên'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.employee.full_name} - {self.title}"

    def is_expired(self):
        """Kiểm tra đã hết hạn"""
        if self.expiry_date:
            return self.expiry_date < date.today()
        return False

class LeaveBalance(models.Model):
    """Model quản lý số ngày phép của nhân viên"""
    employee = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        related_name='leave_balances',
        verbose_name='Nhân viên'
    )
    year = models.IntegerField(
        verbose_name='Năm',
        validators=[MinValueValidator(2000), MaxValueValidator(2100)]
    )
    total_days = models.DecimalField(
        max_digits=5,
        decimal_places=1,
        default=12,
        verbose_name='Tổng số ngày phép'
    )
    used_days = models.DecimalField(
        max_digits=5,
        decimal_places=1,
        default=0,
        verbose_name='Số ngày đã sử dụng'
    )
    remaining_days = models.DecimalField(
        max_digits=5,
        decimal_places=1,
        default=12,
        verbose_name='Số ngày còn lại'
    )
    carried_over = models.DecimalField(
        max_digits=5,
        decimal_places=1,
        default=0,
        verbose_name='Số ngày chuyển từ năm trước'
    )
    notes = models.TextField(
        blank=True,
        null=True,
        verbose_name='Ghi chú'
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Ngày tạo')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Ngày cập nhật')

    class Meta:
        verbose_name = 'Số dư phép'
        verbose_name_plural = 'Số dư phép'
        ordering = ['-year', 'employee__full_name']
        unique_together = ['employee', 'year']

    def __str__(self):
        return f"{self.employee.full_name} - {self.year}: {self.remaining_days}/{self.total_days} ngày"

    def save(self, *args, **kwargs):
        """Tự động tính số ngày còn lại"""
        self.remaining_days = self.total_days + self.carried_over - self.used_days
        super().save(*args, **kwargs)

    def update_used_days(self):
        """Cập nhật số ngày đã sử dụng từ các đơn nghỉ phép đã duyệt"""
        from datetime import timedelta
        
        approved_leaves = LeaveRequest.objects.filter(
            employee=self.employee,
            status='approved',
            start_date__year=self.year
        )
        
        total_used = 0
        for leave in approved_leaves:
            if leave.start_date and leave.end_date:
                days = (leave.end_date - leave.start_date).days + 1
                total_used += days
        
        self.used_days = total_used
        self.save()