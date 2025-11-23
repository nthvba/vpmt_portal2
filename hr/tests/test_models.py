from django.test import TestCase
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
from hr.models import Department, Position, Employee, LeaveType, LeaveRequest


class DepartmentModelTest(TestCase):
    def setUp(self):
        self.department = Department.objects.create(
            code='IT',
            name='Phòng IT',
            is_active=True
        )
    
    def test_department_creation(self):
        self.assertEqual(self.department.code, 'IT')
        self.assertEqual(self.department.name, 'Phòng IT')
        self.assertTrue(self.department.is_active)
    
    def test_department_str(self):
        self.assertEqual(str(self.department), 'Phòng IT')


class PositionModelTest(TestCase):
    def setUp(self):
        self.position = Position.objects.create(
            code='DEV',
            name='Developer',
            level=4,
            is_active=True
        )
    
    def test_position_creation(self):
        self.assertEqual(self.position.code, 'DEV')
        self.assertEqual(self.position.name, 'Developer')
        self.assertEqual(self.position.level, 4)
    
    def test_position_str(self):
        self.assertEqual(str(self.position), 'Developer')


class EmployeeModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.department = Department.objects.create(
            code='IT',
            name='Phòng IT'
        )
        self.position = Position.objects.create(
            code='DEV',
            name='Developer'
        )
        self.employee = Employee.objects.create(
            user=self.user,
            employee_code='EMP001',
            full_name='Nguyễn Văn A',
            gender='male',
            date_of_birth='1990-01-01',
            phone='0123456789',
            personal_email='nguyenvana@example.com',
            department=self.department,
            position=self.position,
            join_date=timezone.now().date(),
            basic_salary=10000000,
            annual_leave_days=12
        )
    
    def test_employee_creation(self):
        self.assertEqual(self.employee.employee_code, 'EMP001')
        self.assertEqual(self.employee.full_name, 'Nguyễn Văn A')
        self.assertEqual(self.employee.gender, 'male')
    
    def test_employee_str(self):
        self.assertEqual(str(self.employee), 'EMP001 - Nguyễn Văn A')
    
    def test_get_age(self):
        age = self.employee.get_age()
        self.assertIsInstance(age, int)
        self.assertGreater(age, 0)
    
    def test_get_working_years(self):
        years = self.employee.get_working_years()
        self.assertIsInstance(years, float)
        self.assertGreaterEqual(years, 0)


class LeaveTypeModelTest(TestCase):
    def setUp(self):
        self.leave_type = LeaveType.objects.create(
            code='AL',
            name='Nghỉ phép năm',
            description='Nghỉ phép năm có lương',
            color='#007bff',
            is_paid=True,
            requires_approval=True,
            max_days_per_year=12
        )
    
    def test_leave_type_creation(self):
        self.assertEqual(self.leave_type.code, 'AL')
        self.assertEqual(self.leave_type.name, 'Nghỉ phép năm')
        self.assertTrue(self.leave_type.is_paid)
    
    def test_leave_type_str(self):
        self.assertEqual(str(self.leave_type), 'Nghỉ phép năm')


class LeaveRequestModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        self.department = Department.objects.create(
            code='IT',
            name='Phòng IT'
        )
        self.position = Position.objects.create(
            code='DEV',
            name='Developer'
        )
        self.employee = Employee.objects.create(
            user=self.user,
            employee_code='EMP001',
            full_name='Nguyễn Văn A',
            gender='male',
            date_of_birth='1990-01-01',
            phone='0123456789',
            personal_email='test@example.com',
            department=self.department,
            position=self.position,
            join_date=timezone.now().date(),
            basic_salary=10000000
        )
        self.leave_type = LeaveType.objects.create(
            code='AL',
            name='Nghỉ phép năm',
            is_paid=True
        )
        self.leave_request = LeaveRequest.objects.create(
            employee=self.employee,
            leave_type=self.leave_type,
            start_date=timezone.now().date(),
            end_date=timezone.now().date() + timedelta(days=2),
            reason='Nghỉ phép cá nhân',
            created_by=self.user
        )
    
    def test_leave_request_creation(self):
        self.assertEqual(self.leave_request.employee, self.employee)
        self.assertEqual(self.leave_request.leave_type, self.leave_type)
        self.assertEqual(self.leave_request.status, 'pending')
    
    def test_leave_request_str(self):
        expected = f"{self.employee.full_name} - {self.leave_type.name}"
        self.assertEqual(str(self.leave_request), expected)
    
    def test_calculate_total_days(self):
        self.leave_request.save()
        self.assertEqual(self.leave_request.total_days, 3)
