from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import date, timedelta
import random

from hr.models import (
    Department, Position, Employee, LeaveType, LeaveRequest
)


class Command(BaseCommand):
    help = 'Create test data for HR module'

    def handle(self, *args, **kwargs):
        self.stdout.write('Creating HR test data...')

        # Create admin user if not exists
        admin_user, created = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@example.com',
                'is_staff': True,
                'is_superuser': True,
            }
        )
        if created:
            admin_user.set_password('admin123')
            admin_user.save()
            self.stdout.write(self.style.SUCCESS('Created admin user'))

        # Create departments
        departments_data = [
            {'code': 'BDH', 'name': 'Ban Giám đốc'},
            {'code': 'HC', 'name': 'Phòng Hành chính'},
            {'code': 'KT', 'name': 'Phòng Kế toán'},
            {'code': 'IT', 'name': 'Phòng Công nghệ thông tin'},
            {'code': 'KD', 'name': 'Phòng Kinh doanh'},
            {'code': 'NS', 'name': 'Phòng Nhân sự'},
        ]

        departments = []
        for dept_data in departments_data:
            dept, created = Department.objects.get_or_create(
                code=dept_data['code'],
                defaults={
                    'name': dept_data['name'],
                    'created_by': admin_user,
                }
            )
            departments.append(dept)
            if created:
                self.stdout.write(f'Created department: {dept.name}')

        # Create positions
        positions_data = [
            {'code': 'GD', 'name': 'Giám đốc', 'level': 1},
            {'code': 'PGD', 'name': 'Phó Giám đốc', 'level': 2},
            {'code': 'TP', 'name': 'Trưởng phòng', 'level': 3},
            {'code': 'PP', 'name': 'Phó phòng', 'level': 4},
            {'code': 'NV', 'name': 'Nhân viên', 'level': 5},
            {'code': 'TV', 'name': 'Thực tập viên', 'level': 6},
        ]

        positions = []
        for pos_data in positions_data:
            pos, created = Position.objects.get_or_create(
                code=pos_data['code'],
                defaults={
                    'name': pos_data['name'],
                    'level': pos_data['level'],
                    'created_by': admin_user,
                }
            )
            positions.append(pos)
            if created:
                self.stdout.write(f'Created position: {pos.name}')

        # Create leave types
        leave_types_data = [
            {'code': 'AL', 'name': 'Nghỉ phép năm', 'is_paid': True, 'max_days': 12, 'color': '#007bff'},
            {'code': 'SL', 'name': 'Nghỉ ốm', 'is_paid': True, 'max_days': 30, 'color': '#dc3545'},
            {'code': 'ML', 'name': 'Nghỉ thai sản', 'is_paid': True, 'max_days': 180, 'color': '#e83e8c'},
            {'code': 'UL', 'name': 'Nghỉ không lương', 'is_paid': False, 'max_days': None, 'color': '#6c757d'},
            {'code': 'BL', 'name': 'Nghỉ việc riêng', 'is_paid': True, 'max_days': 3, 'color': '#ffc107'},
        ]

        leave_types = []
        for lt_data in leave_types_data:
            lt, created = LeaveType.objects.get_or_create(
                code=lt_data['code'],
                defaults={
                    'name': lt_data['name'],
                    'is_paid': lt_data['is_paid'],
                    'max_days_per_year': lt_data['max_days'],
                    'color': lt_data['color'],
                }
            )
            leave_types.append(lt)
            if created:
                self.stdout.write(f'Created leave type: {lt.name}')

        # Create sample employees
        first_names = ['Nguyễn', 'Trần', 'Lê', 'Phạm', 'Hoàng', 'Huỳnh', 'Phan', 'Vũ', 'Võ', 'Đặng']
        middle_names = ['Văn', 'Thị', 'Minh', 'Hữu', 'Đức', 'Thanh', 'Quốc', 'Anh', 'Tuấn', 'Ngọc']
        last_names = ['An', 'Bình', 'Cường', 'Dũng', 'Hà', 'Hùng', 'Linh', 'Mai', 'Nam', 'Phương', 'Quân', 'Tâm', 'Thảo', 'Tú', 'Vân']

        for i in range(1, 21):
            # Create user
            username = f'nv{i:03d}'
            email = f'{username}@example.com'
            
            user, user_created = User.objects.get_or_create(
                username=username,
                defaults={
                    'email': email,
                    'first_name': random.choice(last_names),
                    'last_name': f"{random.choice(first_names)} {random.choice(middle_names)}",
                }
            )
            
            if user_created:
                user.set_password('123456')
                user.save()

            # Create employee
            if not hasattr(user, 'employee'):
                full_name = f"{user.last_name} {user.first_name}"
                
                employee = Employee.objects.create(
                    user=user,
                    employee_code=f'NV{i:04d}',
                    full_name=full_name,
                    gender=random.choice(['M', 'F']),
                    date_of_birth=date(
                        random.randint(1980, 2000),
                        random.randint(1, 12),
                        random.randint(1, 28)
                    ),
                    phone=f'0{random.randint(300000000, 999999999)}',
                    personal_email=email,
                    department=random.choice(departments),
                    position=random.choice(positions[3:]),  # Only NV, PP, TV
                    join_date=date(
                        random.randint(2015, 2023),
                        random.randint(1, 12),
                        random.randint(1, 28)
                    ),
                    basic_salary=random.randint(8000000, 30000000),
                    is_active=True,
                    created_by=admin_user,
                )
                self.stdout.write(f'Created employee: {employee.full_name}')

                # Create some leave requests
                if random.random() > 0.5:
                    start_date = date.today() + timedelta(days=random.randint(-30, 30))
                    end_date = start_date + timedelta(days=random.randint(1, 5))
                    
                    leave_request = LeaveRequest.objects.create(
                        employee=employee,
                        leave_type=random.choice(leave_types),
                        start_date=start_date,
                        end_date=end_date,
                        reason='Nghỉ phép test',
                        status=random.choice(['pending', 'approved', 'rejected']),
                        created_by=user,
                    )
                    
                    if leave_request.status in ['approved', 'rejected']:
                        leave_request.approved_by = admin_user
                        leave_request.approved_at = timezone.now()
                        leave_request.save()

        self.stdout.write(self.style.SUCCESS('Successfully created HR test data'))
