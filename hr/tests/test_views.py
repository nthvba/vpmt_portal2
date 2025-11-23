from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User, Permission
from hr.models import Department, Position, Employee, LeaveType, LeaveRequest


class EmployeeViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        # Add permissions
        self.user.user_permissions.add(
            Permission.objects.get(codename='view_employee'),
            Permission.objects.get(codename='add_employee'),
            Permission.objects.get(codename='change_employee'),
            Permission.objects.get(codename='delete_employee')
        )
        self.client.login(username='testuser', password='testpass123')
        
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
            join_date='2020-01-01',
            basic_salary=10000000
        )
    
    def test_employee_list_view(self):
        response = self.client.get(reverse('hr:employee_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Nguyễn Văn A')
    
    def test_employee_detail_view(self):
        response = self.client.get(
            reverse('hr:employee_detail', args=[self.employee.pk])
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'EMP001')
    
    def test_employee_create_view(self):
        response = self.client.get(reverse('hr:employee_create'))
        self.assertEqual(response.status_code, 200)
    
    def test_employee_update_view(self):
        response = self.client.get(
            reverse('hr:employee_edit', args=[self.employee.pk])
        )
        self.assertEqual(response.status_code, 200)


class LeaveRequestViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        # Add permissions
        self.user.user_permissions.add(
            Permission.objects.get(codename='view_leaverequest'),
            Permission.objects.get(codename='add_leaverequest'),
            Permission.objects.get(codename='change_leaverequest')
        )
        self.client.login(username='testuser', password='testpass123')
        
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
            join_date='2020-01-01',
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
            start_date='2024-01-10',
            end_date='2024-01-12',
            reason='Nghỉ phép cá nhân',
            created_by=self.user
        )
    
    def test_leave_request_list_view(self):
        response = self.client.get(reverse('hr:leave_request_list'))
        self.assertEqual(response.status_code, 200)
    
    def test_leave_request_detail_view(self):
        response = self.client.get(
            reverse('hr:leave_request_detail', args=[self.leave_request.pk])
        )
        self.assertEqual(response.status_code, 200)
    
    def test_leave_request_create_view(self):
        response = self.client.get(reverse('hr:leave_request_create'))
        self.assertEqual(response.status_code, 200)

