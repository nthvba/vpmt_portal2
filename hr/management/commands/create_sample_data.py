from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
import random
from hr.models import Department, Position, Employee, LeaveType, LeaveRequest


class Command(BaseCommand):
    help = 'Create sample data for HR module'

    def handle(self, *args, **kwargs):
        self.stdout.write('Creating sample data...')
        
        # Create Departments
        self.stdout.write('Creating departments...')
        departments = [
            {'code': 'IT', 'name': 'Phòng Công nghệ thông tin'},
            {'code': 'HR', 'name': 'Phòng Nhân sự'},
            {'code': 'ACC', 'name': 'Phòng Kế toán'},
            {'code': 'SALE', 'name': 'Phòng Kinh doanh'},
            {'code': 'MKT', 'name': 'Phòng Marketing'},
        ]
        
        dept_objects = []
        for dept_data in departments:
            dept, created = Department.objects.get_or_create(
                code=dept_data['code'],
                defaults={'name': dept_data['name']}
            )
            dept_objects.append(dept)
            if created:
                self.stdout.write(f'  Created department: {dept.name}')
        
        # Create Positions
        self.stdout.write('Creating positions...')
        positions = [
            {'code': 'CEO', 'name': 'Giám đốc điều hành', 'level': 1},
            {'code': 'MGR', 'name': 'Quản lý', 'level': 2},
            {'code': 'TL', 'name': 'Trưởng nhóm', 'level': 3},
            {'code': 'SE', 'name': 'Nhân viên chính', 'level': 4},
            {'code': 'JE', 'name': 'Nhân viên', 'level': 5},
        ]
        
        pos_objects = []
        for pos_data in positions:
            pos, created = Position.objects.get_or_create(
                code=pos_data['code'],
                defaults={
                    'name': pos_data['name'],
                    'level': pos_data['level']
                }
            )
            pos_objects.append(pos)
            if created:
                self.stdout.write(f'  Created position: {pos.name}')
        
        # Create Leave Types
        self.stdout.write('Creating leave types...')
        leave_types = [
            {
                'code': 'AL',
                'name': 'Nghỉ phép năm',
                'description': 'Nghỉ phép năm có lương',
                'color': '#007bff',
                'is_paid': True,
                'requires_approval': True,
                'max_days_per_year': 12
            },
            {
                'code': 'SL',
                'name': 'Nghỉ ốm',
                'description': 'Nghỉ ốm có lương',
                'color': '#dc3545',
                'is_paid': True,
                'requires_approval': True,
                'max_days_per_year': 30
            },
            {
                'code': 'UL',
                'name': 'Nghỉ không lương',
                'description': 'Nghỉ không lương',
                'color': '#6c757d',
                'is_paid': False,
                'requires_approval': True,
                'max_days_per_year': None
            },
            {
                'code': 'ML',
                'name': 'Nghỉ thai sản',
                'description': 'Nghỉ thai sản có lương',
                'color': '#e83e8c',
                'is_paid': True,
                'requires_approval': True,
                'max_days_per_year': 180
            },
            {
                'code': 'PL',
                'name': 'Nghỉ phép cá nhân',
                'description': 'Nghỉ phép cá nhân',
                'color': '#17a2b8',
                'is_paid': False,
                'requires_approval': True,
                'max_days_per_year': 5
            },
        ]
        
        lt_objects = []
        for lt_data in leave_types:
            lt, created = LeaveType.objects.get_or_create(
                code=lt_data['code'],
                defaults=lt_data
            )
            lt_objects.append(lt)
            if created:
                self.stdout.write(f'  Created leave type: {lt.name}')
        
        # Create Sample Employees
        self.stdout.write('Creating employees...')
        first_names = ['Nguyễn', 'Trần', 'Lê', 'Phạm', 'Hoàng', 'Huỳnh', 'Võ', 'Đặng']
        middle_names = ['Văn', 'Thị', 'Minh', 'Hữu', 'Đức', 'Thanh', 'Anh', 'Quốc']
        last_names = ['An', 'Bình', 'Cường', 'Dũng', 'Hải', 'Hùng', 'Linh', 'Mai', 'Nam', 'Phương']
        
        for i in range(20):
            # Create user
            username = f'employee{i+1:03d}'
            email = f'{username}@company.com'
            
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    'email': email,
                    'first_name': random.choice(last_names),
                    'last_name': f"{random.choice(first_names)} {random.choice(middle_names)}"
                }
            )
            
            if created:
                user.set_password('password123')
                user.save()
            
            # Create employee
            employee_code = f'EMP{timezone.now().year}{i+1:04d}'
            
            if not Employee.objects.filter(employee_code=employee_code).exists():
                employee = Employee.objects.create(
                    user=user,
                    employee_code=employee_code,
                    full_name=f"{user.last_name} {user.first_name}",
                    gender=random.choice(['male', 'female']),
                    date_of_birth=timezone.now().date() - timedelta(days=random.randint(8000, 15000)),
                    phone=f'09{random.randint(10000000, 99999999)}',
                    personal_email=email,
                    department=random.choice(dept_objects),
                    position=random.choice(pos_objects),
                    join_date=timezone.now().date() - timedelta(days=random.randint(30, 1000)),
                    basic_salary=random.randint(8000000, 30000000),
                    annual_leave_days=12,
                    is_active=True
                )
                self.stdout.write(f'  Created employee: {employee.full_name}')
        
        # Create Sample Leave Requests
        self.stdout.write('Creating leave requests...')
        employees = Employee.objects.all()
        admin_user = User.objects.filter(is_superuser=True).first()
        
        if not admin_user:
            admin_user = User.objects.first()
        
        for _ in range(30):
            employee = random.choice(employees)
            leave_type = random.choice(lt_objects)
            start_date = timezone.now().date() + timedelta(days=random.randint(-60, 60))
            end_date = start_date + timedelta(days=random.randint(1, 5))
            
            leave_request = LeaveRequest.objects.create(
                employee=employee,
                leave_type=leave_type,
                start_date=start_date,
                end_date=end_date,
                reason=f'Nghỉ phép {leave_type.name.lower()}',
                status=random.choice(['pending', 'approved', 'rejected']),
                created_by=admin_user
            )
            
            if leave_request.status in ['approved', 'rejected']:
                leave_request.approved_by = admin_user
                leave_request.approved_at = timezone.now()
                leave_request.approval_note = 'Đã xử lý'
                leave_request.save()
        
        self.stdout.write(self.style.SUCCESS('Sample data created successfully!'))
